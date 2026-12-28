"""TML routes — specs/007-tml-timeline/contracts/http-routes.md (S-048, S-051 / S-052)."""
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from .. import ui
from .. import moods
from .. import clock
from ..hlt import dashboard, self_tracked
from . import diary, journey, weeks

DIARY_METRICS = ("weight", "temperature", "heart_rate", "bedtime", "wakeup")   # D-136: HLT Group 1, entered with the diary
TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ui.install(TEMPLATES)


def register(app: FastAPI, conn: sqlite3.Connection) -> None:
    def mother(user_id: str) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Unknown mother")
        return row

    def page(request: Request, name: str, status: int = 200, **ctx) -> HTMLResponse:
        return TEMPLATES.TemplateResponse(request, name, ctx, status_code=status)

    def media_exists(rel: str | None) -> bool:
        return bool(rel) and (Path(diary.MEDIA_DIR) / rel).is_file()

    @app.get("/m/{user_id}/metrics/baby", response_class=HTMLResponse)
    def baby_history(request: Request, user_id: str):
        user = mother(user_id)
        today = clock.now().date().isoformat()
        visits = conn.execute("""SELECT * FROM VISIT WHERE user_id=? AND visit_date<=?
                                 ORDER BY visit_date DESC, visit_id""", (user_id, today)).fetchall()
        hearts = {}
        for row in conn.execute("""SELECT visit_id, value, unit FROM HEALTH_METRIC_RECORD
                                   WHERE user_id=? AND metric='Fetal heart rate' AND source='From visit'
                                   AND substr(measured_at,1,10)<=? ORDER BY measured_at DESC""", (user_id, today)):
            hearts.setdefault(row["visit_id"], []).append({"metric": "Fetal heart rate",
                                                          "value": f"{row['value']} {row['unit'] or ''}".strip()})
        previous = {}
        last = None
        for visit in reversed(visits):
            if visit["estimated_fetal_weight"] is not None and visit["ultrasound_report_date"]:
                previous[visit["visit_id"]] = last
                last = {"g": visit["estimated_fetal_weight"], "at": visit["ultrasound_report_date"]}
        return page(request, "baby_history.html", user=user, visits=visits, hearts=hearts, media_exists=media_exists,
                    previous=previous, fetal_reference=dashboard.reference_range(conn))

    @app.get("/m/{user_id}/timeline", response_class=HTMLResponse)
    def timeline(request: Request, user_id: str, week: int | None = None, saved: int = 0):
        user = mother(user_id)
        w = weeks.load_week(conn, user_id, week, clock.now().date())
        if w is None:
            return RedirectResponse(f"/m/{user_id}/setup", status_code=303)
        today = clock.now().date()
        strip = weeks.week_days(w, today)
        photos = journey.photos(journey.load(conn, user_id, "Full journey", clock.now()), media_exists)   # D-215
        return page(request, "timeline.html", user=user, w=w, saved=saved, media_exists=media_exists, strip=strip, photos=photos,
                    growth=weeks.illustration(w["week"]), size_of=weeks.size_of(w["week"]), week_options=range(weeks.FIRST_WEEK, weeks.LAST_WEEK + 1),
                    today_cell=next((d for d in strip if d["is_today"]), None))

    @app.get("/m/{user_id}/timeline/day/{day}", response_class=HTMLResponse)
    def timeline_day(request: Request, user_id: str, day: str, baby_only: bool = False):
        """One day of the week view (D-75, D-80): the same data as S-048, read-only."""
        user = mother(user_id)
        edd_row = conn.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id = ?", (user_id,)).fetchone()
        if edd_row is None:
            return RedirectResponse(f"/m/{user_id}/setup", status_code=303)
        try:
            when = date.fromisoformat(day)
        except ValueError:
            raise HTTPException(404, "Unknown day")
        edd, today = date.fromisoformat(edd_row[0]), clock.now().date()
        n = weeks.current_week(edd, when)
        if when > today or not weeks.FIRST_WEEK <= n <= weeks.LAST_WEEK:
            raise HTTPException(404, "Unknown day")
        w = weeks.load_week(conn, user_id, n, today)
        cell = next(d for d in weeks.week_days(w, today) if d["iso"] == day)
        return page(request, "day.html", user=user, baby_only=baby_only, day=cell, week=n, week_day=weeks.day_of_week(edd, when), media_exists=media_exists,
                    visits=[v for v in w["visits"] if v["visit_date"] == day],
                    fetal_reference=dashboard.reference_range(conn), previous_weight=weeks.previous_fetal_weight(conn, user_id, day),
                    rows=next((d["rows"] for d in w["days"] if d["day"] == day), []),
                    diary=[e for e in w["diary"] if e["entry_date"] == day])

    def form_page(request: Request, user, form: dict, errors: dict, status: int = 200):
        edd = conn.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id = ?", (user["user_id"],)).fetchone()
        current = weeks.current_week(date.fromisoformat(edd[0]), clock.now().date()) if edd else None
        return page(request, "diary_form.html", status, user=user, form=form, errors=errors, moods=diary.MOODS, max_photos=diary.MAX_PHOTOS, saved_mood=moods.saved(conn, user["user_id"], clock.now().date()),
                    current=current, today=clock.now().date(),
                    progress=weeks.progress(date.fromisoformat(edd[0]), clock.now().date()) if edd else None)

    @app.get("/m/{user_id}/diary/new", response_class=HTMLResponse)
    def diary_new(request: Request, user_id: str):
        return form_page(request, mother(user_id), {}, {})

    @app.post("/m/{user_id}/diary", response_class=HTMLResponse)
    async def diary_save(request: Request, user_id: str):
        """D-136 (proposed): the diary also takes today's light metrics (HLT Group 1); either part may be left empty, not both."""
        user = mother(user_id)
        form = await request.form()
        photos = [(f.filename, data) for f in form.getlist("photos") if hasattr(f, "read") and (data := await f.read())]
        text, mood, now = form.get("text") or "", form.get("mood") or None, clock.now()
        metrics = {k: (form.get(k) or "").strip() for k in DIARY_METRICS}
        has_metrics = any(metrics.values())
        write_entry = bool(text.strip() or photos or mood) or not has_metrics
        stamp = now.strftime(self_tracked.FORM_TIME)        # measured now: the diary has no time fields
        metric_form = {**metrics, **{f"{k}_at": stamp for k in ("weight", "temperature", "heart_rate")}}
        errors = diary.validate(text, mood, photos) if write_entry else {}
        if has_metrics:
            errors.update(self_tracked.check(conn, user_id, metric_form, now)[0])
        if errors:
            return form_page(request, user, {"text": text, "mood": mood or "", **metrics}, errors, 422)
        try:
            if has_metrics:
                self_tracked.save(conn, user_id, metric_form, now)
                weeks.clear(user_id)
            if write_entry:
                diary.save(conn, user_id, text, mood, photos, now)
        except (diary.DiaryError, self_tracked.EntryError) as e:
            return form_page(request, user, {"text": text, "mood": mood or "", **metrics}, e.errors, 422)
        to = f"/m/{user_id}/diary/saved" if has_metrics else f"/m/{user_id}/timeline?saved=1"
        if request.headers.get("accept") == "application/json":      # app.js stays on the form until it is saved (D-222)
            return JSONResponse({"to": to})
        return RedirectResponse(to, status_code=303)

    @app.get("/m/{user_id}/diary/saved", response_class=HTMLResponse)
    def diary_saved(request: Request, user_id: str):
        """D-136, D-137 level 1 (proposed): what she entered today and what comes next, so a value never ends on a blank page."""
        user, now = mother(user_id), clock.now()
        today = [r for r in dashboard.load(conn, user_id, now)["self_tracked"] if r["at"][:10] == now.date().isoformat()]
        return page(request, "diary_saved.html", user=user, rows=today)

    @app.get("/m/{user_id}/journey", response_class=HTMLResponse)
    def journey_page(request: Request, user_id: str, stage: str = ""):
        """S-105: TML US-4, FR-013."""
        user = mother(user_id)
        j = journey.load(conn, user_id, stage, clock.now())
        if j is None:
            return RedirectResponse(f"/m/{user_id}/setup", status_code=303)
        return page(request, "journey.html", user=user, j=j, media_exists=media_exists, photos=journey.photos(j, media_exists))

    @app.get("/m/{user_id}/journey/album", response_class=HTMLResponse)
    def journey_album(request: Request, user_id: str, stage: str = "", print: int = 0):
        """FR-014, BR-007: print-ready page, nothing stored."""
        user = mother(user_id)
        j = journey.load(conn, user_id, stage, clock.now())
        if j is None:
            return RedirectResponse(f"/m/{user_id}/setup", status_code=303)
        if not j["can_export"]:
            return RedirectResponse(f"/m/{user_id}/journey?stage={quote(j['stage'])}", status_code=303)
        return page(request, "album.html", user=user, j=j, media_exists=media_exists, auto_print=bool(print))

    @app.get("/media/{path:path}")
    def media(path: str):
        base = Path(diary.MEDIA_DIR).resolve()
        target = (base / path).resolve()
        if base not in target.parents or not target.is_file():
            raise HTTPException(404, "Not found")
        return FileResponse(target)
