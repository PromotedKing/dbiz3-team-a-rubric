"""ACC onboarding routes — specs/005-acc-onboarding/contracts/http-routes.md (S-001, S-104, S-007 / S-046, S-008)."""
import sqlite3
import uuid
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from .. import appointment_demo, clock, moods, tci_booking, tci_feed, ui, visit_plan, webguard
from ..alr import my_reports
from ..alr.reports import gestational_week
from ..alr.validation import GROUP2
from ..cli import call_notes
from ..hlt import dashboard, history
from ..tml import diary, weeks
from . import entry, notices, profile, setup, tour

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ui.install(TEMPLATES)
FIRST = "mb360_first_opening"      # D-208 (proposed): signing in shows the first opening on this browser; "consent", then "setup"
DEMO_STATE = {"tci-000133": "No visit yet", "tci-000200": "The doctor asked her to come early", "tci-000123": "Check-up tomorrow"}
SKIPPED = "mb360_skipped_visits"   # D-190 (proposed): the visits a doctor asked for that she chose not to book


def skip_key(response_id: str) -> str:
    """The demo data keeps its IDs when the server starts again: a choice made on the earlier data must not hide the new card."""
    return response_id + "".join(c for c in ui.DATA_SINCE or "" if c.isdigit())
IDENTITY = ("tci_account_ref", "full_name", "date_of_birth", "sex", "phone", "record_code")
# BUG-32 (D-121 proposed): the forms of the simulated TCI app carry a signature of the identity they post
TEMPLATES.env.globals["identity_sig"] = lambda values, **over: webguard.sign_identity(
    IDENTITY, {**{k: (values[k] if k in values.keys() else "") for k in IDENTITY}, **over})
GUIDE_PAGES = (   # BR-008, D-186 (proposed): what the sub-app does for her, one service per page (title, text, urgent line)
    ("Grow with your baby, week by week", "See your week and ultrasound images, and write a diary for your baby.", None),
    ("Visit results come to the app", "Blood pressure, fetal heart rate, ultrasound images and check-up reminders come from Thu Cuc. You do not type them again.", None),
    ("Something feels wrong? Tell a nurse", "Send a symptom or a value you measured. A nurse at Thu Cuc sees it and answers you.", "Emergency: call 115"),
    ("Any question? Ask the chatbot", "Ask about pregnancy at any time. The chatbot does not replace your doctor's advice.", None),
)


def register(app: FastAPI, conn: sqlite3.Connection) -> None:
    def page(request: Request, name: str, status: int = 200, **ctx) -> HTMLResponse:
        return TEMPLATES.TemplateResponse(request, name, ctx, status_code=status)

    page_of = page     # guide() has a query parameter called "page"

    def mother(user_id: str) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Unknown mother")
        return row

    def go(user_id: str, step: str) -> RedirectResponse:
        return RedirectResponse(f"/m/{user_id}/{step}", status_code=303)

    def signed_in(user_id: str, step: str) -> RedirectResponse:
        """Opened from the TCI app: the session goes with the browser (FR-015)."""
        response = go(user_id, step)
        response.set_cookie(entry.COOKIE, entry.latest_session(conn, user_id) or "", httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    async def identity_of(request: Request) -> dict:
        """BUG-32 (D-121 proposed): the account code of a mother is accepted only from the simulated TCI app's own signed form
        or from the team (the D-82 password on the hosted app). D-205 (proposed): without a code, as "Simulate another TCI
        account" sends it, the identity makes a new invented mother, so nobody else's data can be opened with it."""
        form = await request.form()
        ident = {k: (form.get(k) or "").strip() for k in IDENTITY}
        trusted = getattr(request.app.state, "trusted_tester", None)
        if ident["tci_account_ref"] and not webguard.identity_is_signed(IDENTITY, ident, form.get("sig")) and trusted is not None and not trusted(request):
            raise HTTPException(403, "This TCI identity was not sent by the TCI app (QA BUG-32).")
        ident["tci_account_ref"] = ident["tci_account_ref"] or f"tci-sim-{uuid.uuid4().hex[:8]}"
        return ident

    host_account, signed_in_tci, remember_host = tci_booking.register(app, conn, page)
    app.state.tci_account = host_account          # mb360.server reopens the sub-app from it (D-100)

    @app.get("/tci", response_class=HTMLResponse)
    def tci_home(request: Request):
        """Màn 1: the home screen of the TCI app, signed in as the account chosen on the sign-in screen (D-208, proposed)."""
        account = signed_in_tci(request)
        if account is None:
            return RedirectResponse("/tci/accounts", status_code=303)
        return page(request, "tci_home.html", account=account, fields=IDENTITY, today=clock.now().date())

    @app.get("/tci/accounts", response_class=HTMLResponse)
    def tci_accounts(request: Request, new: bool = False):
        """D-208 (proposed): the sign-in screen of the simulated TCI app (spec-ACC §10 Q9 is still open)."""
        return sign_in_page(request, new)

    def sign_in_page(request: Request, new: bool, form=None, status: int = 200):
        # D-145 (proposed): one mother per appointment case: none yet (An Nhiên), tomorrow (Lan), later but asked to come earlier (Mai)
        today, mothers = clock.now().date(), []
        for ref, state in DEMO_STATE.items():
            account = conn.execute("SELECT * FROM USER_ACCOUNT WHERE tci_account_ref = ?", (ref,)).fetchone()
            if account is not None:
                edd = tci_feed.hospital_edd(conn, account["user_id"])
                mothers.append({"ref": ref, "name": account["full_name"], "state": state,
                                "week": gestational_week(date.fromisoformat(edd), today) if edd else None})
        return page(request, "tci_accounts.html", status, mothers=mothers, new=new, form=form or {}, today=today)

    @app.post("/tci/login", response_class=HTMLResponse)
    async def tci_login(request: Request):
        """D-208 (proposed): one of the listed mothers, or a new invented one; then the TCI home under her name."""
        form = {k: str(v) for k, v in (await request.form()).items()}
        if "account" in form:
            row = conn.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = ?", (form["account"],)).fetchone()
            if form["account"] not in DEMO_STATE or row is None:       # BUG-32: nobody else's account can be opened here
                raise HTTPException(404, "Unknown account")
            user_id = row["user_id"]
        else:
            user_id = entry.simulate_account(conn, *(form.get(k, "") for k in ("full_name", "date_of_birth", "phone")), clock.now())
            if user_id is None:
                return sign_in_page(request, True, form, 422)
        response = remember_host(RedirectResponse("/tci", status_code=303), user_id)
        for cookie in (entry.COOKIE, "tci_mb360_return", tour.COOKIE):
            response.delete_cookie(cookie)
        return first_opening(response, "consent")

    def first_opening(response: RedirectResponse, step: str) -> RedirectResponse:
        """Kept in the browser, not in the data: several people can use the demo as the same mother at once."""
        response.set_cookie(FIRST, step, httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    def next_step(request: Request, user_id: str) -> str:
        return "setup" if FIRST in request.cookies else entry.next_step(conn, user_id)

    @app.post("/tci/open", response_class=HTMLResponse)
    async def tci_open(request: Request):
        ident = await identity_of(request)
        outcome, user_id = entry.open_subapp(conn, ident, clock.now())
        if outcome == "not_female":
            return page(request, "not_female.html")
        if outcome == "consent" or request.cookies.get(FIRST) == "consent":
            return page(request, "consent.html", ident=ident, error=None)
        outcome = next_step(request, user_id)
        return remember_host(signed_in(user_id, outcome), user_id)

    @app.post("/tci/consent", response_class=HTMLResponse)
    async def tci_consent(request: Request):
        form = await request.form()
        ident = await identity_of(request)
        if form.get("action") == "later":           # BR-004: nothing is saved
            return RedirectResponse("/tci", status_code=303)
        try:
            user_id = entry.agree(conn, ident, form.get("agree") == "on", clock.now())
        except entry.EntryError as e:
            return page(request, "consent.html", 422, ident=ident, error=e)
        response = remember_host(signed_in(user_id, "guide"), user_id)
        return first_opening(response, "setup") if FIRST in request.cookies else response

    @app.get("/m/{user_id}/guide", response_class=HTMLResponse)
    def guide(request: Request, user_id: str, page_no: int = 1, page: int = 0):
        n = min(max(page or page_no, 1), len(GUIDE_PAGES))
        return page_of(request, "guide.html", user=mother(user_id), n=n, GUIDE_PAGES=GUIDE_PAGES, setup_next=next_step(request, user_id) == "setup")

    @app.get("/m/{user_id}/guide/done")
    def guide_done(request: Request, user_id: str):
        mother(user_id)
        return go(user_id, next_step(request, user_id))

    def setup_page(request: Request, user, form: dict, errors: dict, status: int = 200):
        today, hospital_edd = clock.now().date(), tci_feed.hospital_edd(conn, user["user_id"]) or ""
        active = "LMP" if form.get("date_type") == "LMP" else "EDD"

        def way(date_type: str) -> dict:
            value = (form.get("date") or "") if date_type == active else hospital_edd if date_type == "EDD" else ""
            wrong = "date" in setup.validate({"date_type": date_type, "date": value}, today)
            return {"type": date_type, "date": value, "from_hospital": date_type == "EDD" and bool(value) and value == hospital_edd,
                    "card": None if wrong else setup.calculate(date_type, date.fromisoformat(value), today)}

        return page(request, "setup.html", status, user=user, form=form, errors=errors, today=today, trimester_of=weeks.trimester,
                    ways={"active": active, "list": [way("EDD"), way("LMP")]})

    @app.get("/m/{user_id}/setup", response_class=HTMLResponse)
    def setup_get(request: Request, user_id: str, date_type: str = "EDD", date: str = ""):
        user = mother(user_id)
        if next_step(request, user_id) == "home":      # BR-006
            return go(user_id, "home")
        prefill = tci_feed.hospital_edd(conn, user_id) if date_type == "EDD" and "date" not in request.query_params else ""
        form = {"date_type": date_type, "date": date or prefill or ""}
        first_visit = conn.execute("SELECT MIN(visit_date) FROM VISIT WHERE user_id=?", (user_id,)).fetchone()[0]
        form["first_visit_date"] = first_visit or ""
        return setup_page(request, user, form, {})

    @app.post("/m/{user_id}/setup", response_class=HTMLResponse)
    async def setup_post(request: Request, user_id: str):
        user = mother(user_id)
        if next_step(request, user_id) == "home":
            return go(user_id, "home")
        form = {k: v for k, v in (await request.form()).items()}
        # D-180 (proposed): the week is worked out again, or the kind of date changed, without saving; a POST, so that her
        # height and weight are kept and never appear in the address
        preview = form.pop("preview", None)
        if preview in ("EDD", "LMP"):
            form |= {"date_type": preview, "date": (tci_feed.hospital_edd(conn, user_id) or "") if preview == "EDD" else ""}
        if preview:                                    # D-187 (proposed): a wrong date is said at once, an empty one is not
            errors = setup.validate(form, clock.now().date()) if form.get("date") else {}
            return setup_page(request, user, form, {k: v for k, v in errors.items() if k == "date"})
        try:
            setup.save(conn, user_id, form, clock.now())
        except setup.SetupError as e:
            return setup_page(request, user, form, e.errors, 422)
        response = with_tour(go(user_id, "home"))
        response.delete_cookie(FIRST)
        return response

    def with_tour(response: RedirectResponse) -> RedirectResponse:
        """FR-030: the next Home shows the tour once; a cookie, so "←" back to Home never starts it again."""
        response.set_cookie(tour.COOKIE, "1", max_age=600, httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    @app.get("/m/{user_id}/tour")
    def tour_again(user_id: str):
        """FR-030: "Show the app tour again" on S-103: the guide pages (S-104), then the app tour (D-180, D-188 proposed)."""
        mother(user_id)
        return with_tour(go(user_id, "guide"))

    @app.get("/m/{user_id}/home", response_class=HTMLResponse)
    def home(request: Request, user_id: str, saved: int = 0):
        user = mother(user_id)
        appointment_demo.create_reminders(conn, clock.now(), user_id)
        profile = conn.execute("SELECT * FROM PREGNANCY_PROFILE WHERE user_id = ?", (user_id,)).fetchone()
        if profile is None:                          # BR-006
            return go(user_id, "setup")
        flags = conn.execute("SELECT metric FROM WATCH_FLAG WHERE user_id = ? AND active = 1 ORDER BY metric", (user_id,)).fetchall()
        handling = conn.execute("SELECT COUNT(*) FROM CARE_CASE WHERE user_id = ? AND status <> 'Resolved'", (user_id,)).fetchone()[0]
        today, edd = clock.now().date(), date.fromisoformat(profile["edd"])
        week = gestational_week(edd, today)
        health = dashboard.load(conn, user_id, clock.now())
        last_visit_week = None
        if health["visit_date"]:
            try:
                last_visit_week = gestational_week(edd, date.fromisoformat(health["visit_date"]))
            except ValueError:
                pass
        appointment = tci_feed.next_appointment(conn, user_id, clock.now())
        routine = visit_plan.next_routine_visit(week, visit_plan.appointment_week(edd, today, appointment, gestational_week),
                                                visit_plan.visit_weeks(conn, user_id, today))   # D-129, D-160
        hidden = request.cookies.get(SKIPPED, "").split(".")
        response = page(request, "home.html", user=user, baby=weeks.latest_baby(conn, user_id), given_name=user["full_name"].split()[-1], saved=saved, today_iso=today.isoformat(),
                    routine_visit=routine, moods=diary.MOODS, saved_mood=moods.saved(conn, user_id, today),
                    week=week, week_day=weeks.day_of_week(edd, today), edd=profile["edd"], days_left=(edd - today).days,
                    stage=weeks.illustration(week), progress=weeks.progress(edd, today), trimester=weeks.trimester(week),
                    flags=[m for m in GROUP2 if m in {f["metric"] for f in flags}], handling=handling, unread_count=ui.unread(user_id),
                    appointment=appointment, later_visit=next((r["appointment_at"] for r in tci_feed.appointments(conn, user_id, clock.now())[0][1:]), None), latest_notice=notices.home_notice(conn, user_id),
                    requested_visits=[v for v in notices.requested_visits(conn, user_id, clock.now()) if skip_key(v["id"]) not in hidden], open_alert=my_reports.open_alert(conn, user_id),
                    d=health, trends=history.previews(conn, user_id, clock.now()), last_visit_week=last_visit_week)    # self-tracked cards and latest status (S-008 #8, #12 – #15)
        if tour.COOKIE in request.cookies:
            response.delete_cookie(tour.COOKIE)
        return response

    @app.get("/m/{user_id}/notices", response_class=HTMLResponse)
    def notices_page(request: Request, user_id: str, type: str = "", unread: bool = False):
        """S-009 behind the "From doctor" tab (D-80): FR-025."""
        mother(user_id)
        appointment_demo.create_reminders(conn, clock.now(), user_id)
        active = type if type in notices.TYPES else ""
        unread_only = unread or type == notices.UNREAD
        return page(request, "notices.html", user=mother(user_id),
                    open_alert=my_reports.open_alert(conn, user_id),
                    days=notices.days_for(notices.cards_for(conn, user_id, active, unread_only=unread_only)), active=active, now_iso=clock.now().isoformat(),
                    types=notices.TYPES, unread_count=notices.unread_count(conn, user_id), unread_only=unread_only)

    @app.post("/m/{user_id}/notices/read-all")
    def notices_read_all(user_id: str):
        mother(user_id)
        notices.mark_all_read(conn, user_id, clock.now())
        return RedirectResponse(f"/m/{user_id}/notices", status_code=303)

    @app.get("/m/{user_id}/notices/{notification_id}")
    def notice_open(request: Request, user_id: str, notification_id: str):
        """FR-026: marks it read. An answer from clinical staff opens Màn 10 (U9); anything else its target (S-009 SR-001)."""
        user = mother(user_id)
        target = notices.open_notice(conn, user_id, notification_id, clock.now())
        if target is None:
            raise HTTPException(404, "Unknown notification")
        d = notices.detail(conn, user_id, notification_id)
        if d is None:
            return RedirectResponse(target, status_code=303)
        return page(request, "notice_detail.html", user=user, d=d, target=target)

    @app.post("/m/{user_id}/notices/{notification_id}/understood")
    def notice_understood(user_id: str, notification_id: str):
        """D-181 (proposed): "Understood" on an answer of an open case is recorded for the staff member."""
        mother(user_id)
        notices.understood(conn, user_id, notification_id, clock.now())
        return RedirectResponse(f"/m/{user_id}/notices/{notification_id}", status_code=303)

    @app.post("/m/{user_id}/close")
    def close_app(request: Request, user_id: str):
        """S-083 "Close app": FR-019 ends the sub-app session, FR-021 clears its cookie; the TCI account stays signed in."""
        mother(user_id)
        entry.end_session(conn, request.cookies.get(entry.COOKIE), user_id, clock.now())
        response = RedirectResponse("/tci", status_code=303)
        response.delete_cookie(entry.COOKIE)
        return response

    @app.get("/session-expired", response_class=HTMLResponse)
    def session_expired(request: Request):
        """S-043. Sessions are not checked before Session 11 (no sign-in); reachable from the demo start page."""
        return page(request, "expired.html", 401)

    @app.get("/m/{user_id}/profile", response_class=HTMLResponse)
    def profile_page(request: Request, user_id: str, saved: int = 0):
        """S-103: ACC US-3 #1, FR-023."""
        return page(request, "profile.html", user=mother(user_id), p=profile.load(conn, user_id, clock.now()), saved=saved,
                    call_summary=call_notes.allowed(conn, user_id))

    @app.post("/m/{user_id}/profile/call-summary")
    async def call_summary(request: Request, user_id: str):
        """CLI BR-031 (D-219 proposed): the mother allows AI summaries of her calls, or no longer (S-103)."""
        mother(user_id)
        value = (await request.form()).get("value")
        if value not in ("0", "1"):
            raise HTTPException(422, "Unknown choice")
        try:
            call_notes.allow(conn, user_id, value == "1", clock.now())
        except ValueError as e:
            raise HTTPException(409, str(e))
        return RedirectResponse(f"/m/{user_id}/profile", status_code=303)

    def edit_form(request: Request, user, form: dict, errors: dict, status: int = 200):
        return page(request, "edit_profile.html", status, user=user, p=profile.load(conn, user["user_id"], clock.now()), form=form, errors=errors)

    @app.get("/m/{user_id}/profile/edit", response_class=HTMLResponse)
    def profile_edit(request: Request, user_id: str):
        """S-011: ACC US-3 #2, FR-024."""
        user = mother(user_id)
        p = profile.load(conn, user_id, clock.now())
        if p["edd"] is None:                         # BR-006
            return go(user_id, "setup")
        return edit_form(request, user, {"edd": p["edd"], "height_cm": "" if p["height_cm"] is None else p["height_cm"]}, {})

    @app.post("/m/{user_id}/profile/edit", response_class=HTMLResponse)
    async def profile_save(request: Request, user_id: str):
        user = mother(user_id)
        if profile.load(conn, user_id, clock.now())["edd"] is None:    # BR-006, like the GET; was a 500 error (15/11/2026)
            return go(user_id, "setup")
        form = {k: v for k, v in (await request.form()).items()}
        try:
            profile.save(conn, user_id, form, clock.now())
        except profile.ProfileError as e:
            return edit_form(request, user, form, e.errors, 422)
        return RedirectResponse(f"/m/{user_id}/profile?saved=1", status_code=303)

    @app.get("/m/{user_id}/settings/notifications", response_class=HTMLResponse)
    def notification_settings(request: Request, user_id: str):
        """S-010."""
        return page(request, "notif_settings.html", user=mother(user_id), prefs=profile.preferences(conn, user_id))

    @app.post("/m/{user_id}/settings/notifications", response_class=HTMLResponse)
    async def notification_toggle(request: Request, user_id: str):
        user = mother(user_id)
        form = await request.form()
        try:
            profile.set_switch(conn, user_id, form.get("key") or "", form.get("value") == "1", clock.now())
        except profile.ProfileError:
            return page(request, "notif_settings.html", 422, user=user, prefs=profile.preferences(conn, user_id))
        return RedirectResponse(f"/m/{user_id}/settings/notifications", status_code=303)

    @app.get("/m/{user_id}/appointments", response_class=HTMLResponse)
    def appointments(request: Request, user_id: str, tab: str = "current"):
        user = mother(user_id)
        if not entry.valid_session(conn, request.cookies.get(entry.COOKIE), user_id, clock.now()):
            raise HTTPException(404, "Appointment list not found")
        current, past = tci_feed.appointments(conn, user_id, clock.now())
        history = tab == "history"
        return page(request, "appointments.html", user=user, rows=past if history else current,
                    history=history, today=clock.now().date().isoformat(),
                    requested_visits=notices.requested_visits(conn, user_id, clock.now()))

    @app.post("/m/{user_id}/requested-visits/{response_id}/skip")
    def skip_requested_visit(request: Request, user_id: str, response_id: str):
        """D-190 (proposed): "Do not book" takes the card off Home; the visit stays in S-106 until its day has passed."""
        mother(user_id)
        if response_id not in {v["id"] for v in notices.requested_visits(conn, user_id, clock.now())}:
            raise HTTPException(404, "Visit not found")
        ids = [i for i in request.cookies.get(SKIPPED, "").split(".") if i and i != skip_key(response_id)]
        response = RedirectResponse(f"/m/{user_id}/home", status_code=303)
        # shortcut: remembered on this phone only, store it with the mother once the hospital wants to see who declined
        response.set_cookie(SKIPPED, ".".join([*ids, skip_key(response_id)][-20:]), max_age=31536000, httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    @app.post("/m/{user_id}/requested-visits/{response_id}/coming")
    def coming_now(user_id: str, response_id: str):
        """D-201 (proposed): "I am coming" on the red card; the doctor sees it on his case page."""
        mother(user_id)
        if not notices.coming(conn, user_id, response_id, clock.now()):
            raise HTTPException(404, "Visit not found")
        return RedirectResponse(f"/m/{user_id}/home", status_code=303)

    @app.get("/m/{user_id}/appointments/{appointment_id}", response_class=HTMLResponse)
    def appointment_detail(request: Request, user_id: str, appointment_id: str):
        user = mother(user_id)
        row = tci_feed.appointment(conn, user_id, appointment_id, clock.now())
        if row is None or not entry.valid_session(conn, request.cookies.get(entry.COOKIE), user_id, clock.now()):
            raise HTTPException(404, "Appointment not found")
        return page(request, "appointment_detail.html", user=user, row=row)
