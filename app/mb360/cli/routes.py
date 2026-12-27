"""Clinical web routes — specs/002-cli-core/contracts/http-routes.md (S-061, S-064)."""
import re
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from .. import audit, clock, kpi, persona, ui, visit_invite
from ..acc import notices as mother_notices
from ..alr import thresholds
from . import actions, call_notes, call_routes, case_detail, dashboard, doctor_view, duty, head_view, instructions, notices, nurse_view, queue, visit_summary
from . import assign as assigning     # D-167: `assign` below is the head nurse's route
from . import roster as rostering     # D-168: FR-043, the roster page

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ui.install(TEMPLATES)
# Look only: one colour family per stage of a case, the same on the overview, the board, the list and the case page
STATUS_CLASS = {"Not viewed": "s-new", "Viewed": "s-seen", "Escalated to doctor": "s-esc", "Resolved": "s-done"}
TEMPLATES.env.filters["status_class"] = lambda status: STATUS_CLASS.get(status, "")
TEMPLATES.env.globals["response_target"] = actions.RESPONSE_TARGET_MIN      # ALR SC-001 (D-122 overdue tag)
# FR-042: the CASE_ASSIGNMENT reasons as the case page and, since D-171, the nurse's Notifications read them
TEMPLATES.env.globals["assign_reasons"] = {
    "New case": "New case", "Late": "Late", "Handed back": "Handed back", "Shift end": "Shift end",
    "Head nurse": "By the head nurse", "Taken": "Taken", "Absent": "Absent", "Reassigned": "Reassigned",
    "Doctor on duty": "Doctor on duty", "Responsible doctor": "Responsible doctor", "All doctors": "All doctors",
    "Doctor overdue": "Doctor did not answer in time", "Backup doctor": "Backup doctor on duty"}


def waited(minutes) -> str:
    """How long a case has waited, as staff read it: minutes, then hours and minutes as on the S-061 mockup
    ("26 h 47 min"), then from two days on days and hours ("8 days 7 h", not "199 h") — 19/12/2026, UI."""
    if minutes is None:
        return "—"
    minutes = max(int(minutes), 0)
    if minutes < 60:
        return ui.t("{m} min", m=minutes)
    if minutes < 48 * 60:
        return ui.t("{h} h {m} min", h=minutes // 60, m=minutes % 60)
    return ui.t("{d} days {h} h", d=minutes // 1440, h=minutes % 1440 // 60)


TEMPLATES.env.filters["waited"] = waited


def ago(minutes) -> str:
    """D-182 (proposed): how long ago, as "{t} ago" reads it — "under 1 min" instead of "0 min"."""
    return ui.t("under 1 min") if minutes is not None and minutes < 1 else waited(minutes)


def short_time(text: str | None, day: str = "") -> str:
    """D-182 (proposed): "20:33" for a time of the day `day` ("YYYY-MM-DD"), else "21/12 · 09:12"."""
    if not text:
        return ""
    return text[11:16] if text[:10] == day else f"{text[8:10]}/{text[5:7]} · {text[11:16]}"


def rich(label: str, plain: tuple = (), **fields) -> Markup:
    """D-182 (proposed): a label whose fields stand in bold, except those in `plain`; the label and every value are escaped."""
    text = escape(ui.t(label, **{k: "{" + k + "}" for k in fields}))
    return text.format(**{k: escape(v) if k in plain else Markup("<b>{}</b>").format(v) for k, v in fields.items()})


TEMPLATES.env.filters.update(ago=ago, short_time=short_time, problem=nurse_view.problem)
TEMPLATES.env.globals["rich"] = rich
TEMPLATES.env.globals.update(call_sections=call_notes.SECTIONS, glucose_labels=thresholds.GLUCOSE_LABELS)
TEMPLATES.env.filters["given_name"] = doctor_view.given_name
TEMPLATES.env.globals.update(doctor_status=doctor_view.STATUS, doctor_why=doctor_view.WHY)

# 19/12/2026 (UI): after an action the case page says what was done (`?done=`), in the staff member's language
DONE = {"view": "Case taken.", "take": "Case taken.", "acknowledge": "Case taken.",
        "hand_back": "Case handed back: other nurses can take it now.",
        "take_over": "You took over this case.", "pass_on": "Passed to another doctor", "give_doctor": "Given to another doctor",
        "escalate": "Case escalated to the doctor.", "close": "Case closed.",
        "assign": "Case assigned.", "guidance": "Guidance sent to the mother."}
FILTERS = ["Not viewed", "Viewed", "Escalated to doctor", "Resolved", "All"]
TO_HANDLE = "To handle"   # D-171 (proposed): a nurse's default filter — Not viewed and Viewed, the cases still hers to handle
NURSE_FILTERS = [TO_HANDLE] + FILTERS
# T-06: the boundary nurse of the seed (S06 in data/seed/seed-report.md) carries this filler so that her name and her
# login account are exactly 100 characters. The row stays in the seed for the tests; the demo build (ui.SHOWCASE, that
# is mb360.server and the hosted app) leaves her out of the picker, so that a tester never meets the padding.
# The boundary guidance template (seed tpl-G07, title and content at their maximum length) carries the same filler and
# leaves the template picker of the case page on the demo build in the same way.
BOUNDARY_FILLER = " sample text"


def register(app: FastAPI, conn: sqlite3.Connection) -> None:
    def staff(staff_id: str) -> dict:
        """The staff member with `on_duty` as it is now (a nurse's shifts — BR-019, D-131 proposed). D-167 (proposed):
        every clinical-web request first writes the moves that fell due (BR-024, BR-025); a second read writes nothing.
        D-169 (proposed, research R1): then a nurse on shift who has not started it starts it with this request."""
        assigning.settle_all(conn, clock.now())
        assigning.check_in(conn, staff_id, clock.now())
        try:
            return actions.staff_info(conn, staff_id)
        except actions.ActionError as e:
            raise HTTPException(e.status, e.message)

    def page(request: Request, name: str, **ctx) -> HTMLResponse:
        if ctx.get("me") is not None and name not in ("staff_metrics.html", "head_measures.html"):   # BR-016 (D-125): urgent cases on every page but Measures (no names there)
            skip = ctx["case"]["case_id"] if name == "case.html" else None     # the open case is not pushed again
            ctx.setdefault("urgent", queue.urgent_summary(conn, ctx["me"], skip=skip))
            ctx.setdefault("shift_notice", shift_notice(ctx["me"]))
        if ctx.get("me") is not None:
            me, at = ctx["me"], clock.now()
            if name in ("case.html", "staff_mother.html") or name in audit.PAGES:      # D-174 (proposed), D-175
                audit.viewed(conn, me["staff_id"], at, ctx["case"] if name == "case.html" else
                             {"case_id": None, "user_id": ctx["r"]["user_id"]} if name == "staff_mother.html" else None)
            if me["role"] == "Doctor":     # D-184 (proposed): his cases, for the red frame, the two numbers of the menu and the reminders
                rows = ctx.setdefault("hers", doctor_view.hers(conn, me, at))
                ctx["doctor_now"] = [r for r in doctor_view.urgent(rows) if name != "case.html" or r["case_id"] != ctx["case"]["case_id"]]
                ctx["doctor_urgent"], ctx["badge"] = len(doctor_view.urgent(rows)), len(doctor_view.waiting(rows))
                ctx["moved_up"] = doctor_view.moved_up(rows)
                ctx["act_limits"] = {lvl: r["act_within_min"] for lvl, r in duty.rules(conn).items()}
            ctx.setdefault("reminders", reminders(me, at))                             # FR-047, BR-029 (D-171)
            ctx.setdefault("now_iso", at.strftime("%Y-%m-%dT%H:%M:%S"))
            if me["role"] == "Nurse":
                head = bool(me["is_head_nurse"])
                need = (ctx["need"] if "need" in ctx else head_view.needs(conn, me["staff_id"], at)) if head else []
                # FR-047; D-183 (proposed): for the head nurse, every case that waits for her
                ctx.setdefault("notice_count", notices.new_given(conn, me["staff_id"]) if not head else len(need) + sum(
                    1 for r in queue.list_cases(conn, None, scope=queue.OWN, viewer=me["staff_id"]) if r["status"] in queue.OPEN
                    and not r["acknowledged"] and r["case_id"] not in {n["case_id"] for n in need}))
                # D-182 (proposed): her urgent cases not acknowledged, one line per mother, for the red frame and the pop-up;
                # the banner of a nurse who is not the head nurse keeps only the cases nobody holds
                ctx["take_now"] = nurse_view.take_groups(conn, ctx["urgent"]["popup"], at) if ctx.get("urgent") else []
                if head:                       # D-183 (proposed): the pop-up of frame 2b says who let the case run late
                    known = {n["case_id"]: n for n in need}
                    for line in ctx["take_now"]:
                        for r in line["cases"]:
                            r.update({k: known[r["case_id"]][k] for k in ("story", "why")} if r["case_id"] in known else {"story": None})
                        line["story"] = line["cases"][0]["story"]
                    if name == "staff_assign.html":      # there the same cases stand first with the same buttons (as D-182)
                        ctx["take_now"] = [] if ctx.get("pick") else [line for line in ctx["take_now"] if any(r["story"] is None for r in line["cases"])]
                if ctx.get("urgent") and not head:
                    ctx["urgent"] = queue.only_free(ctx["urgent"])
                if head:
                    ctx.setdefault("need_count", len(need))
        status = ctx.pop("status_code", 200)
        return TEMPLATES.TemplateResponse(request, name, ctx, status_code=status)

    def reminders(me: dict, at) -> list[dict]:
        """FR-047, BR-029 (D-171, proposed): the cases this staff member holds and has not handled, with the mother's name
        and the reminder times, for the page script (nothing is stored)."""
        out, doctor = [], me["role"] == "Doctor"
        for r in assigning.reminders(conn, me["staff_id"], at):
            row = doctor_view.for_case(conn, [], r["case_id"], me, at) if doctor else queue.find(conn, r["case_id"])
            if row is not None:
                out.append(dict(r, **(doctor_view if doctor else nurse_view).reminder_words(r, row)))
        return out

    def plain_nurse(me: dict) -> bool:
        """D-182 (proposed): the screens of the team's template of 22/12/2026 are the nurse's; the head nurse (D-183) and
        the doctors (D-184) have theirs."""
        return me["role"] == "Nurse" and not me["is_head_nurse"]

    def head_nurse(me: dict) -> bool:
        """D-183 (proposed): the screens of the canvas "Ref UI Điều dưỡng trưởng" are the head nurse's."""
        return me["role"] == "Nurse" and bool(me["is_head_nurse"])

    def head_cases(request: Request, me: dict, status: str, flag: str, sort: str, scope: str, holder: str, level: str, days: str, done: str, show: str):
        """S-061 for the head nurse (D-183, proposed): every case of the ward by tab, scope, holder, level and day sent. An
        address with a status of the older list still opens those cases."""
        at, staff_id = clock.now(), me["staff_id"]
        need = head_view.needs(conn, staff_id, at)
        everything = head_view.ward(conn, staff_id, at, need)
        tabs = dict(head_view.TABS)
        flag = flag if flag in dashboard.FLAGS else ""
        done = "today" if done == "today" else ""
        active = "Resolved" if done else "Open" if flag else status if status in tabs or status in head_view.OLDER else "Open"
        order = sort if sort in (queue.DUE, queue.PRIORITY, queue.NEWEST) else queue.DUE
        scope = scope if scope in (queue.OWN, queue.FREE, queue.MINE) else queue.EVERYONE
        level = level if level in queue.LEVEL_ORDER else ""
        days = int(days) if days.isdigit() and int(days) in nurse_view.DAYS else 0
        limit = int(show) if show.isdigit() and int(show) > 0 else head_view.PAGE_ROWS
        people = head_view.holders(everything)
        holder = holder if holder in {p[0] for p in people} or actions_staff(holder) else ""
        found = nurse_view.filtered(head_view.in_scope(everything, scope, staff_id), at, level=level, days=days)
        if holder:
            found = [r for r in found if r["holder_id"] == holder]
        if flag:
            ids = dashboard.flagged_ids(dashboard.cases(conn, at, viewer=staff_id), flag)
            found = [r for r in found if r["case_id"] in ids]
        if done:
            ids = {r["case_id"] for r in nurse_view.closed_today(everything, at)}
            found = [r for r in found if r["case_id"] in ids]
        rows = [r for r in found if (tabs.get(active) or head_view.OLDER[active])(r)]
        rows = sorted(rows, key=lambda r: r["closed_at"] or "", reverse=True) if active == "Resolved" else queue.sort_cases(rows, order)
        if order == queue.DUE and active != "Resolved":
            rows.sort(key=lambda r: not r["late"])                                 # stable: late first, then the time left
        asked = {k: v for k, v in (("scope", scope if scope != queue.EVERYONE else ""), ("holder", holder), ("level", level), ("days", days or ""),
                                   ("sort", order if order != queue.DUE else ""), ("flag", flag)) if v}
        panel = rostering.now(conn, at)
        scopes = head_view.SCOPES if scope != queue.MINE else (*head_view.SCOPES, (queue.MINE, "Mine and free"))
        return page(request, "head_cases.html", me=me, need=need, rows=rows[:limit], total=len(rows), active=active, order=order, scope=scope, scopes=scopes,
                    more=urlencode({"status": active, **asked, **({"done": done} if done else {}), "show": limit + head_view.PAGE_ROWS}) if len(rows) > limit else "",
                    tabs=[(key, sum(test(r) for r in found), urlencode({"status": key, **asked})) for key, test in head_view.TABS],
                    sorts=(queue.DUE, queue.PRIORITY, queue.NEWEST), holder=holder, holders=people, level=level, levels=tuple(queue.LEVEL_ORDER),
                    days=days, periods=nurse_view.DAYS, flag=flag, done=done, open_total=sum(r["status"] != "Resolved" for r in everything),
                    flag_label=dashboard.FLAGS[flag][0] if flag else "Done today" if done else active if active in head_view.OLDER else None,
                    acts={lvl: r["act_within_min"] for lvl, r in duty.rules(conn).items()}, away={n["staff_id"] for n in panel["nurses"] if n["state"] == rostering.AWAY},
                    badge=notices.count(conn, staff_id, me["role"]), nav="cases", today=at.strftime("%Y-%m-%d"))

    def actions_staff(staff_id: str) -> bool:
        return bool(staff_id) and conn.execute("SELECT 1 FROM STAFF WHERE staff_id = ?", (staff_id,)).fetchone() is not None

    def shift_notice(me: dict) -> dict | None:
        """D-134 (proposed): shortly before her shift ends, a nurse who still holds open cases is asked to hand them back
        or have them reassigned — otherwise they fall free silently at the end of her shift (BR-019)."""
        end = me.get("shift_end")
        if me["role"] != "Nurse" or end is None or (end - clock.now()).total_seconds() > duty.SHIFT_END_NOTICE_MIN * 60:
            return None
        held = [r for r in queue.list_cases(conn, None, viewer=me["staff_id"], scope=queue.OWN) if r["status"] in ("Not viewed", "Viewed")]
        return {"end": end, "n": len(held)} if held else None

    @app.get("/staff", response_class=HTMLResponse)
    def staff_select(request: Request):
        rows = [actions.staff_info(conn, r[0]) for r in conn.execute("SELECT staff_id FROM STAFF ORDER BY role DESC, is_head_nurse DESC, full_name")]
        if ui.SHOWCASE:
            rows = [row for row in rows if BOUNDARY_FILLER not in row["full_name"]]
        return page(request, "staff_select.html", staff_rows=rows)

    @app.post("/staff/sign-in")
    def staff_sign_in(staff_id: str = Form(...)):
        """D-107: one sign-in screen for both roles; the staff member picked leads to her own view (Nurse / Doctor)."""
        return RedirectResponse(landing(staff(staff_id)), status_code=303)

    def landing(me: dict) -> str:
        """Everyone lands on "My work" (the head nurse: the ward overview); a doctor too since D-184 (was the case list, D-144)."""
        return f"/staff/{me['staff_id']}/dashboard"

    def side_queue(me: dict, current: str) -> list[dict]:
        """D-144 (proposed): on a wide screen the case page keeps the queue beside it (R2 of cli-flow-ui-handover.md):
        the staff member's open cases in the list's default tab, by priority; the open case is marked, never left out."""
        scope = queue.EVERYONE if me["is_head_nurse"] else queue.MINE
        rows = [r for r in queue.list_cases(conn, None, viewer=me["staff_id"], order=queue.PRIORITY, scope=scope) if r["status"] != "Resolved"]
        top = rows[:20]
        if current not in {r["case_id"] for r in top}:          # another nurse's or a closed case: still shown, on top
            mine = next((r for r in rows if r["case_id"] == current), None) or queue.find(conn, current)
            top = ([mine] if mine else []) + top
        return top

    def spark(history, record) -> list[dict]:
        """D-144 (proposed): the last 7 readings of the case's metric as bars, the reported one marked (R3). Look only:
        the first number of each value (systolic for blood pressure); no threshold is computed here."""
        rows = list(history)[-7:]
        nums = []
        for h in rows:
            m = re.match(r"\s*(\d+(?:[.,]\d+)?)", str(h["value"] or ""))
            nums.append(float(m.group(1).replace(",", ".")) if m else None)
        known = [n for n in nums if n is not None]
        if len(known) < 2:
            return []
        lo, hi = min(known), max(known)
        return [{"value": h["value"], "unit": h["unit"], "at": h["measured_at"],
                 "height": 0 if n is None else round(20 + 80 * (n - lo) / ((hi - lo) or 1)),
                 "current": record is not None and h["measured_at"] == record["measured_at"] and h["value"] == record["value"]}
                for h, n in zip(rows, nums)]

    def filters(source: str, start: str, end: str) -> dict:
        def day(text):
            try:
                return date.fromisoformat(text) if text else None
            except ValueError:
                return None
        return {"source": source if source in dashboard.SOURCES else None, "start": day(start), "end": day(end)}

    @app.get("/staff/{staff_id}")
    def staff_home(staff_id: str):
        return RedirectResponse(landing(staff(staff_id)), status_code=303)

    @app.get("/staff/{staff_id}/dashboard", response_class=HTMLResponse)
    def staff_dashboard(request: Request, staff_id: str):
        """The first page of each role (D-182, D-183, D-184, proposed); every number opens the cases behind it (D-85)."""
        me = staff(staff_id)
        if plain_nurse(me):                # D-182 (proposed): "My work" — what she does now, then what she waits for
            return page(request, "nurse_work.html", me=me, w=nurse_view.work(conn, staff_id, clock.now()), nav="dashboard",
                        badge=notices.count(conn, staff_id, me["role"]), today=clock.now().strftime("%Y-%m-%d"))
        if head_nurse(me):                 # D-183 (proposed): the ward at a glance
            at = clock.now()
            need = head_view.needs(conn, staff_id, at)
            return page(request, "head_overview.html", me=me, need=need, o=head_view.overview(conn, staff_id, at, need), mine=rostering.mine(conn, staff_id, at),
                        badge=notices.count(conn, staff_id, me["role"]), nav="dashboard")
        at = clock.now()                   # D-184 (proposed): "My work" of a doctor
        rows = doctor_view.hers(conn, me, at)
        return page(request, "doctor_work.html", me=me, hers=rows, w=doctor_view.work(rows, at), nav="dashboard", today=at.strftime("%Y-%m-%d"))

    INTENT_LABELS = {"general": "General answer", "lookup": "Data in the app", "needs_nurse": "Nurse offer",
                     "out_of_scope": "Out of scope", "small_talk": "Greetings and help", "hospital_info": "Hospital information"}
    PERIODS = ((7, "Last 7 days"), (30, "Last 30 days"), (0, "All data"))

    @app.get("/staff/{staff_id}/metrics", response_class=HTMLResponse)
    def staff_metrics(request: Request, staff_id: str, days: int = 30):
        """D-113 (proposed): product measures — response time against ALR SC-001, chatbot routing, mothers' use (kpi.py)."""
        me = staff(staff_id)
        days = days if days in kpi.PERIODS else 30
        if head_nurse(me):                 # D-183 (proposed)
            return page(request, "head_measures.html", me=me, m=head_view.measures(conn, clock.now(), days), periods=PERIODS, wide=days == 0,
                        badge=notices.count(conn, staff_id, me["role"]), nav="metrics")
        return page(request, "staff_metrics.html", me=me, m=kpi.measure(conn, clock.now(), days), periods=PERIODS,
                    intents=kpi.INTENTS, intent_labels=INTENT_LABELS, badge=notices.count(conn, staff_id, me["role"]), nav="metrics")

    @app.get("/staff/{staff_id}/notifications", response_class=HTMLResponse)
    def staff_notifications(request: Request, staff_id: str, show: str = ""):
        """S-059 inside the clinical web (D-109, ALR-03): read from the cases, nothing stored (DM-32)."""
        me = staff(staff_id)
        if head_nurse(me):            # D-183 (proposed): what needs her, and what was done on the ward
            at = clock.now()
            need = head_view.needs(conn, staff_id, at)
            found = head_view.events(conn, staff_id, at, need)
            todo = [e for e in found if e["todo"]]
            return page(request, "head_notices.html", me=me, need=need, groups=nurse_view.by_day(todo if show == "todo" else found, at), show="todo" if show == "todo" else "",
                        total=len(found), todo=len(todo), badge=notices.count(conn, staff_id, me["role"]), nav="notifications", today=at.strftime("%Y-%m-%d"))
        if me["role"] == "Nurse":     # FR-047 (D-171; D-182, proposed): what happened to the cases given to her, as sentences
            at = clock.now()
            found = nurse_view.events(conn, staff_id, at, open_only=show != "all")
            return page(request, "nurse_notices.html", me=me, groups=nurse_view.by_day(found, at), show="all" if show == "all" else "open",
                        badge=notices.count(conn, staff_id, me["role"]), nav="notifications", today=at.strftime("%Y-%m-%d"))
        at = clock.now()              # D-184 (proposed): the cases passed or given to the doctor, as sentences
        rows = doctor_view.hers(conn, me, at)
        found = doctor_view.events(rows, me)
        return page(request, "doctor_notices.html", me=me, hers=rows, groups=nurse_view.by_day([e for e in found if e["new"] or show != "todo"], at),
                    show="todo" if show == "todo" else "", nav="notifications", today=at.strftime("%Y-%m-%d"))

    @app.get("/staff/{staff_id}/board", response_class=HTMLResponse)
    def staff_board(request: Request, staff_id: str, source: str = "", start: str = Query("", alias="from"), end: str = Query("", alias="to")):
        """D-85: the cases in columns by status; a card opens its case. D-114 (proposed): a doctor sees only the columns
        from "Escalated to doctor" on; "Not viewed" and "Viewed" are the nurse's work."""
        me = staff(staff_id)
        f = filters(source, start, end)
        statuses = dashboard.DOCTOR_BOARD if me["role"] == "Doctor" else dashboard.STATUSES
        return page(request, "staff_board.html", me=me, columns=dashboard.board(dashboard.cases(conn, clock.now(), viewer=staff_id, **f), statuses=statuses), f=f,
                    sources=dashboard.SOURCES, badge=notices.count(conn, staff_id, me["role"]), nav="board")

    @app.get("/staff/{staff_id}/cases", response_class=HTMLResponse)
    def cases(request: Request, staff_id: str, status: str = "", flag: str = "", sort: str = "", scope: str = "",
              source: str = "", level: str = "", days: str = "", done: str = "", holder: str = "", show: str = ""):
        """S-061 (nurse) and S-061D (doctor): one page, the role view comes from STAFF.role (D-103, D-107)."""
        me = staff(staff_id)
        if plain_nurse(me):
            return nurse_cases(request, me, status, flag, sort, source, level, days, done)
        if head_nurse(me):
            return head_cases(request, me, status, flag, sort, scope, holder, level, days, done, show)
        return doctor_cases(request, me, status, sort, source, level, days, show)

    def doctor_cases(request: Request, me: dict, status: str, sort: str, source: str, level: str, days: str, show: str):
        """S-061D (D-184, proposed; the canvas "Ref UI Bác sĩ"): every case passed or given to this doctor as one table — a tab
        per step with its count, filters by source, level and day, who passed it on, the time left to answer, one action."""
        at, tabs = clock.now(), dict(doctor_view.TABS)
        order = sort if sort in (queue.DUE, queue.NEWEST) else queue.DUE
        source = source if source in dashboard.SOURCES else ""
        level = level if level in queue.LEVEL_ORDER else ""
        days = next((d for d in nurse_view.DAYS if str(d) == days), 1)              # as the canvas: "Day: Today"
        active = status if status in tabs else doctor_view.TODO
        limit = int(show) if show.isdigit() and int(show) > 0 else doctor_view.PAGE_ROWS
        rows = doctor_view.hers(conn, me, at)
        found = doctor_view.filtered(rows, at, source, level, days)
        shown = doctor_view.in_order([r for r in found if r["kind"] in tabs[active]], order)
        asked = {k: v for k, v in (("source", source), ("level", level), ("days", days if days != 1 else ""), ("sort", order if order != queue.DUE else "")) if v != ""}
        return page(request, "doctor_cases.html", me=me, hers=rows, rows=shown[:limit], total=len(shown), active=active, order=order,
                    more=urlencode({"status": active, **asked, "show": limit + doctor_view.PAGE_ROWS}) if len(shown) > limit else "",
                    tabs=[(key, sum(r["kind"] in kinds for r in found), urlencode({"status": key, **asked})) for key, kinds in doctor_view.TABS],
                    sorts=(queue.DUE, queue.NEWEST), source=source, sources=dashboard.SOURCES, level=level, levels=tuple(queue.LEVEL_ORDER), days=days,
                    periods=nurse_view.DAYS, open_total=len(doctor_view.waiting(rows)), nav="cases", today=at.strftime("%Y-%m-%d"))

    def nurse_cases(request: Request, me: dict, status: str, flag: str, sort: str, source: str, level: str, days: str, done: str):
        """S-061 for a nurse who is not the head nurse (D-182, proposed; the team's template): every case assigned to her
        (BR-023) as one table — a tab per status with its count, filters by source, level and day, the time left of the
        limit running on each case, and the one action it waits for."""
        at, staff_id = clock.now(), me["staff_id"]
        order = sort if sort in (queue.DUE, queue.PRIORITY, queue.NEWEST) else queue.DUE
        source = source if source in dashboard.SOURCES else ""
        level = level if level in queue.LEVEL_ORDER else ""
        days = next((d for d in nurse_view.DAYS if str(d) == days), 0)
        flag = flag if flag in dashboard.FLAGS else ""
        done = done if done == "today" else ""                                 # from "Done today" of "My work"
        active = status if status in NURSE_FILTERS else "All" if flag else "Resolved" if done else TO_HANDLE
        everything = nurse_view.hers(conn, staff_id, at)
        found = nurse_view.filtered(everything, at, source, level, days)
        if flag:
            ids = dashboard.flagged_ids(dashboard.cases(conn, at, viewer=staff_id), flag)
            found = [r for r in found if r["case_id"] in ids]
        if done:
            ids = {r["case_id"] for r in nurse_view.closed_today(everything, at)}
            found = [r for r in found if r["case_id"] in ids]
        keep = {TO_HANDLE: queue.OPEN, "All": dashboard.STATUSES}
        shown = {f: [r for r in found if r["status"] in keep.get(f, (f,))] for f in NURSE_FILTERS}
        asked = {k: v for k, v in (("source", source), ("level", level), ("days", days or ""), ("sort", order if order != queue.DUE else ""),
                                   ("flag", flag), ("done", done)) if v}
        rules = duty.rules(conn)
        return page(request, "nurse_cases.html", me=me, rows=nurse_view.lines(queue.sort_cases(shown[active], order), at), active=active,
                    tabs=[(f, len(shown[f]), urlencode({"status": f, **asked})) for f in NURSE_FILTERS], order=order,
                    sorts=(queue.DUE, queue.PRIORITY, queue.NEWEST), source=source, sources=dashboard.SOURCES, level=level,
                    levels=tuple(queue.LEVEL_ORDER), days=days, periods=nurse_view.DAYS, flag=flag, done=done,
                    flag_label=dashboard.FLAGS[flag][0] if flag else "Done today" if done else None,
                    open_total=sum(r["status"] != "Resolved" for r in everything), acts={lvl: r["act_within_min"] for lvl, r in rules.items()},
                    badge=notices.count(conn, staff_id, me["role"]), nav="cases", today=at.strftime("%Y-%m-%d"))

    def guidance_templates(used: set) -> list:
        """The templates a doctor can pick. As T-06: the 100-character boundary template (seed tpl-G07) stays for the tests,
        not in the demo picker, unless an instruction already uses it."""
        rows = conn.execute("SELECT template_id, title, content FROM GUIDANCE_TEMPLATE ORDER BY title").fetchall()
        return [t for t in rows if (t["title"] != persona.RETIRED_TEMPLATE and (not ui.SHOWCASE or BOUNDARY_FILLER not in t["title"]))
                or t["template_id"] in used]

    @app.get("/staff/{staff_id}/mothers", response_class=HTMLResponse)
    def mothers_page(request: Request, staff_id: str):
        """CLI FR-048 (D-175): the mothers in the doctor's care by their latest visit; no case is needed."""
        me = staff(staff_id)
        try:
            rows = instructions.mothers(conn, staff_id, clock.now().date())
        except actions.ActionError as e:
            raise HTTPException(e.status, e.message)
        return page(request, "staff_mothers.html", me=me, rows=rows, badge=notices.count(conn, staff_id, me["role"]), nav="mothers")

    def reviewer(staff_id: str, user_id: str) -> dict:
        """BR-030: the doctor, when he may review this mother's instructions."""
        me = staff(staff_id)
        if me["role"] != "Doctor":
            raise HTTPException(403, instructions.DOCTOR_ONLY)
        if conn.execute("SELECT 1 FROM USER_ACCOUNT WHERE user_id = ?", (user_id,)).fetchone() is None:
            raise HTTPException(404, "Unknown mother")
        if not instructions.may_review(conn, staff_id, user_id, clock.now().date()):
            raise HTTPException(403, "This mother is not in your care (spec-CLI BR-010)")
        return me

    def review_page(request: Request, staff_id: str, user_id: str, form=None, error: str = "", status: int = 200, saved: int = 0):
        me = reviewer(staff_id, user_id)
        r = instructions.review(conn, user_id, clock.now().date())
        values = conn.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE visit_id = ? ORDER BY metric",
                              (r["visit"]["visit_id"],)).fetchall() if r["visit"] else []
        return page(request, "staff_mother.html", me=me, r=r, values=values, picker=visit_invite.picker(clock.now()),
                    next_visit=visit_invite.next_visit(conn, user_id, clock.now()), asked=next(iter(mother_notices.visit_requests(conn, user_id, clock.now())), None), form=form or {}, error=error, saved=saved,
                    templates=guidance_templates({i["template_id"] for i in r["items"]}),
                    calls=call_notes.of_mother(conn, user_id), vsum=visit_summary.build(conn, user_id),
                    badge=notices.count(conn, staff_id, me["role"]), nav="mothers", status_code=status)

    @app.get("/staff/{staff_id}/mothers/{user_id}", response_class=HTMLResponse)
    def mother_page(request: Request, staff_id: str, user_id: str, saved: int = 0):
        return review_page(request, staff_id, user_id, saved=saved)

    def invited(form) -> str:
        try:
            return visit_invite.visit_line(form.get("visit_day") or "", form.get("visit_frame") or "", clock.now())
        except ValueError as e:
            raise HTTPException(422, str(e))

    @app.post("/staff/{staff_id}/mothers/{user_id}/invite")
    async def invite(request: Request, staff_id: str, user_id: str):
        """D-201 (proposed): the doctor read her record and wants her earlier than the visit she booked; no case is needed."""
        form = await request.form()
        reviewer(staff_id, user_id)
        message = (form.get("message") or "").strip()
        if form.get("visit_day") == "now":                                     # only an answer to a report asks her to come now
            raise HTTPException(422, "Choose a day and a time frame that are still ahead")
        if len(message) > 1000:
            raise HTTPException(422, "At most 1000 characters (D-46)")
        visit_invite.send(conn, user_id, staff_id, invited(form), message, clock.now())
        audit.reviewed(conn, staff_id, user_id, clock.now(), "invite")
        return RedirectResponse(f"/staff/{staff_id}/mothers/{user_id}", status_code=303)

    @app.post("/staff/{staff_id}/mothers/{user_id}")
    async def save_review(request: Request, staff_id: str, user_id: str):
        """CLI FR-025, BR-030 (D-175): every choice of the page is saved together; an instruction without a choice stays."""
        form = await request.form()
        reviewer(staff_id, user_id)
        choices = [{"action": form[key], "flag_id": flag, "note": form.get(f"note_{flag}"), "template_id": form.get(f"template_{flag}"),
                    "custom_text": form.get(f"text_{flag}"), "confirmed": form.get(f"confirm_{flag}") == "1"}
                   for key in form if key.startswith("action_") for flag in [key.removeprefix("action_")]]
        if form.get("add_metric"):
            choices.append({"action": instructions.ADD, "metric": form["add_metric"], "note": form.get("add_note"),
                            "template_id": form.get("add_template"), "custom_text": form.get("add_text")})
        if not choices:
            return RedirectResponse(f"/staff/{staff_id}/mothers/{user_id}", status_code=303)
        try:
            instructions.save_review(conn, user_id, staff_id, clock.now(), choices)
        except actions.ActionError as e:
            return review_page(request, staff_id, user_id, form, e.message, e.status)      # what he typed stays on the page
        audit.reviewed(conn, staff_id, user_id, clock.now())
        return RedirectResponse(f"/staff/{staff_id}/mothers/{user_id}?saved=1", status_code=303)

    @app.get("/staff/{staff_id}/cases/{case_id}", response_class=HTMLResponse)
    def case_page(request: Request, staff_id: str, case_id: str, error: str = "", edit: str = "", updated: int = 0, done: str = ""):
        me = staff(staff_id)
        data = case_detail.load(conn, case_id)
        if data is None:
            raise HTTPException(404, "Unknown case")
        try:
            case_row = in_care(staff_id, case_id)                              # BR-010
        except HTTPException as refused:
            given = given_away(me, case_id) if refused.status_code == 403 else None
            if given is None:
                raise
            return page(request, "staff_given.html", me=me, given=given, badge=notices.count(conn, staff_id, me["role"]),
                        nav="cases", status_code=403)
        editing = next((f for f in data["flags"] if f["flag_id"] == edit), None) if me["role"] == "Doctor" else None
        his = {}
        if me["role"] == "Doctor":                                             # D-184 (proposed)
            at = clock.now()
            rows = doctor_view.hers(conn, me, at)
            line = doctor_view.for_case(conn, rows, case_id, me, at)
            his = {"hers": rows, "line": line, "note": doctor_view.nurse_note(conn, line), "today": at.strftime("%Y-%m-%d"),
                   "readings": doctor_view.readings(conn, data["history"], data["history_metric"]), "chart_weeks": doctor_view.weeks(data["history"]),
                   "side": doctor_view.side(rows, line), "picker": visit_invite.picker(at), "next_visit": visit_invite.next_visit(conn, case_row["user_id"], at),
                   "asked": next((a for a in mother_notices.visit_requests(conn, case_row["user_id"], at) if a["case_id"] == case_id), None)}
        return page(request, "case.html", me=me, can=actions.allowed(conn, case_id, staff_id),
                    calls=call_notes.of_mother(conn, case_row["user_id"]),                                       # FR-049 (D-219)
                    vsum=visit_summary.build(conn, case_row["user_id"]) if me["role"] == "Doctor" else None,     # FR-050 (D-220)
                    templates=guidance_templates(set()),
                    to_review=me["role"] == "Doctor" and instructions.may_review(conn, staff_id, case_row["user_id"], clock.now().date())
                    and instructions.review(conn, case_row["user_id"], clock.now().date()),                  # BR-030 (D-175)
                    error=error, editing=editing, group2=instructions.GROUP2, updated=updated,
                    done=done, done_labels={k: ui.t(v) for k, v in DONE.items()},          # 19/12/2026 (UI): what the action did
                    must_escalate=actions.must_escalate(conn, case_id),    # BR-012
                    sees_mood=case_detail.sees_mood(conn, data["case"], me, clock.now().date()),   # D-154
                    routing=actions.route_to(conn, case_row["user_id"], clock.now().date()),   # FR-026, FR-027
                    owner=actions.owner_name(conn, actions._case(conn, case_id)),                  # BR-014
                    acknowledged=assigning.acknowledged(conn, actions._case(conn, case_id)),       # BR-024 (D-167)
                    moves_in=assigning.left_to_backup(conn, actions._case(conn, case_id), clock.now()),   # BR-024 (a)
                    reassign_in=assigning.left_to_system(conn, actions._case(conn, case_id), clock.now()),  # D-169 R16
                    give_in=assigning.left_to_give(conn, actions._case(conn, case_id), clock.now()),        # D-170 R6
                    assignments=assigning.rows(conn, case_id),                                     # FR-042 (D-167)
                    now_row=queue.with_limits(conn, [queue.find(conn, case_id)], clock.now())[0],  # D-171: doctor, time left
                    blocked=actions.nurse_blocked(conn, actions._case(conn, case_id), me) if me["role"] == "Nurse" else None,
                    nurses=queue.workload(conn, queue.find(conn, case_id)) if me["role"] == "Nurse" and me["is_head_nurse"] else [],   # BR-015, FR-036
                    accountable=actions.accountable(conn, actions._case(conn, case_id)),                        # BR-018 (D-131)
                    left_by=actions.last_holder_left(conn, actions._case(conn, case_id)),                       # BR-019
                    her_nurse=queue.her_nurse(conn, queue.find(conn, case_id)),                                  # BR-022 (D-132)
                    timeline=case_detail.timeline(conn, case_id),                                                # D-134
                    level=(queue.find(conn, case_id) or {}).get("level"),                                        # D-141: level in the case head
                    spark=spark(data["history"], data["record"]),                                                # D-144
                    badge=notices.count(conn, staff_id, me["role"]), **(his or {"side": side_queue(me, case_id)}), **data)

    def in_care(staff_id: str, case_id: str):
        """BR-010: the case's mother is in this staff member's care (or the case waits, unassigned, for any doctor —
        BR-011 step 4), or the case is assigned to this doctor; else 403. Checked for the case page and, since the QA report of 17/12/2026 (BUG-29, D-121
        proposed), before every action that writes, so a POST cannot do what the page would refuse to show."""
        case_row = conn.execute("SELECT user_id, assigned_doctor_id, status FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
        if case_row is None:
            raise HTTPException(404, "Unknown case")
        mine = actions.visible_users(conn, staff_id, clock.now().date())
        if mine is not None and case_row["user_id"] not in mine and case_row["assigned_doctor_id"] != staff_id and not (
                queue.waits_for(conn, case_id, staff_id, clock.now())) and not (                # D-122 (QA BUG-34)
                actions._takeover_due(conn, case_id, staff(staff_id))):                          # BR-020 (D-131)
            raise HTTPException(403, "This mother is not in your care (spec-CLI BR-010)")
        return case_row

    def given_away(me: dict, case_id: str) -> dict | None:
        """D-171 (proposed, research R7; BR-028): a doctor refused on an escalated case another doctor has now — who has
        it and since when (the latest move to a doctor, else the escalation). None otherwise (the plain 403)."""
        case = conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()
        if me["role"] != "Doctor" or case is None or case["status"] != assigning.ESCALATED:
            return None
        window = assigning.doctor_window(conn, case)
        doctor = conn.execute("SELECT full_name FROM STAFF WHERE staff_id = ?", (case["assigned_doctor_id"],)).fetchone() \
            if case["assigned_doctor_id"] else None
        if window is None or doctor is None or case["assigned_doctor_id"] == me["staff_id"]:
            return None
        return {"doctor": doctor["full_name"], "since": window[1].strftime(assigning.DB_TIME), "waits_head": window[0] == "head"}

    def act(staff_id: str, case_id: str, fn, *args, done: str = "", to: str = "", **kw):
        staff(staff_id)
        in_care(staff_id, case_id)                                             # BR-010 (BUG-29)
        try:
            fn(conn, case_id, staff_id, clock.now(), *args, **kw)
        except actions.ActionError as e:
            if e.status != 409:
                raise HTTPException(e.status, e.message)
            # 409: the case moved on, e.g. another screen already did this → show it as it is now
            return RedirectResponse(f"/staff/{staff_id}/cases/{case_id}?updated=1", status_code=303)
        audit.acted(conn, staff_id, done, case_id, clock.now())                # D-174 (proposed)
        if to == "assign":                     # D-134: assigned from the "Assign cases" page — stay there
            return RedirectResponse(f"/staff/{staff_id}/assign?done={done}&given={case_id}", status_code=303)
        return RedirectResponse(f"/staff/{staff_id}/cases/{case_id}" + (f"?done={done}" if done in DONE else ""), status_code=303)

    @app.post("/staff/{staff_id}/cases/{case_id}/view")
    def view(staff_id: str, case_id: str):
        return act(staff_id, case_id, actions.mark_viewed, done="view")

    @app.post("/staff/{staff_id}/cases/{case_id}/escalate")
    def escalate(staff_id: str, case_id: str):
        return act(staff_id, case_id, actions.escalate, done="escalate")

    @app.post("/staff/{staff_id}/cases/{case_id}/close")
    def close(staff_id: str, case_id: str):
        return act(staff_id, case_id, actions.close_case, done="close")

    @app.post("/staff/{staff_id}/cases/{case_id}/acknowledge")
    def acknowledge(staff_id: str, case_id: str):
        """FR-039 (D-167, proposed): the nurse the case is assigned to accepts it ("Acknowledge")."""
        return act(staff_id, case_id, actions.acknowledge, done="acknowledge")

    @app.post("/staff/{staff_id}/acknowledge")
    def acknowledge_cases(staff_id: str, case_id: list[str] = Form(...)):
        """FR-039 (D-182, proposed): "Accept 2 cases" — the urgent cases of one mother accepted in one tap, each with its own
        assignment and history row. A case that went to someone else meanwhile is left out; she lands on the first one."""
        staff(staff_id)
        accepted = []
        for one in dict.fromkeys(case_id):
            in_care(staff_id, one)                                             # BR-010
            try:
                actions.acknowledge(conn, one, staff_id, clock.now())
            except actions.ActionError as e:
                if e.status not in (403, 409):
                    raise HTTPException(e.status, e.message)
                continue
            audit.acted(conn, staff_id, "acknowledge", one, clock.now())       # D-174 (proposed)
            accepted.append(one)
        to = f"{accepted[0]}?done=acknowledge" if accepted else f"{case_id[0]}?updated=1"
        return RedirectResponse(f"/staff/{staff_id}/cases/{to}", status_code=303)

    @app.post("/staff/{staff_id}/cases/{case_id}/take")
    def take(staff_id: str, case_id: str):
        """BR-014 / BR-019: take a free case — not viewed yet, handed back, or left at the end of a shift."""
        return act(staff_id, case_id, actions.take, done="take")

    @app.post("/staff/{staff_id}/cases/{case_id}/hand-back")
    def hand_back(staff_id: str, case_id: str):
        """BR-019 (D-131, proposed): the nurse who holds the case gives it back."""
        return act(staff_id, case_id, actions.hand_back, done="hand_back")

    @app.post("/staff/{staff_id}/cases/{case_id}/take-over")
    def take_over(staff_id: str, case_id: str):
        """BR-020 (D-131, proposed): the doctor on duty takes over an urgent case nobody took in time."""
        return act(staff_id, case_id, actions.take_over, done="take_over")

    @app.post("/staff/{staff_id}/cases/{case_id}/pass-on")
    def pass_on(staff_id: str, case_id: str):
        """FR-045 (D-169, proposed): the doctor a case is given to by name passes it to the next doctor step."""
        return act(staff_id, case_id, actions.pass_on, done="pass_on")

    @app.post("/staff/{staff_id}/cases/{case_id}/give-doctor")
    def give_doctor(staff_id: str, case_id: str):
        """FR-046 (D-170, proposed): the head nurse gives on an escalated case its doctor did not answer in time."""
        return act(staff_id, case_id, actions.give_doctor, done="give_doctor")

    @app.post("/staff/{staff_id}/cases/{case_id}/assign")
    def assign(staff_id: str, case_id: str, nurse_id: str = Form(...), back: str = Form("")):
        """BR-015 (D-125, proposed): the head nurse gives the case to a nurse on shift."""
        return act(staff_id, case_id, actions.assign, nurse_id, done="assign", to=back)

    @app.get("/staff/{staff_id}/assign", response_class=HTMLResponse)
    def assign_page(request: Request, staff_id: str, done: str = "", case: str = "", back: str = Query("", alias="from"), given: str = ""):
        """D-134 (proposed): the head nurse's "Assign cases" page — the cases that need her (a nurse or a doctor let them run
        late, BR-017, BR-024, BR-028, or nobody has them) and, for each nurse on shift, what she holds now (FR-036). D-183
        (proposed): `case` opens the box where she chooses who gets it. She still chooses (BR-015)."""
        me = staff(staff_id)
        if not head_nurse(me):
            raise HTTPException(403, "Only the head nurse assigns cases (spec-CLI BR-015)")
        at = clock.now()
        need = head_view.needs(conn, staff_id, at)
        board = sorted(queue.workload(conn, None), key=lambda n: (n["load"], n["full_name"]))       # "Who is free"
        panel = rostering.now(conn, at)
        now_with = queue.find(conn, given) if done == "assign" and given else None
        return page(request, "staff_assign.html", me=me, need=need, groups=head_view.groups(need), board=board, panel=panel,
                    waiting=head_view.waiting_to_accept(conn, staff_id, at), cannot=head_view.cannot(panel), top=max([16] + [n["total"] for n in board]),
                    pick=head_view.picker(conn, staff_id, case, at) if case and me["on_duty"] else None, back="cases" if back == "cases" else "assign",
                    given=now_with if now_with and now_with["owner"] else None, done=done if done in DONE else "",
                    done_text=ui.t(DONE[done]) if done in DONE else "", badge=notices.count(conn, staff_id, me["role"]), nav="assign")

    @app.get("/staff/{staff_id}/roster", response_class=HTMLResponse)
    def roster_page(request: Request, staff_id: str, week: int = 0, shift: str = ""):
        """FR-043 (D-168, proposed): who works which shift this week and who is working now — every staff member, read
        only. D-169 (proposed, research R1): like every clinical-web page it first writes the due moves and the viewer's
        start of shift. D-182 (proposed): one row per nurse; `week` weeks from now, `shift` "night", "day" or both."""
        me = staff(staff_id)
        at = clock.now()
        panel = rostering.now(conn, at)
        return page(request, "staff_roster.html", me=me, panel=panel,
                    board=rostering.board(conn, at, panel, staff_id, max(-52, min(52, week)), shift if shift in ("night", "day") else ""),
                    mine=rostering.mine(conn, staff_id, at) if me["role"] == "Nurse" else None,
                    badge=notices.count(conn, staff_id, me["role"]), nav="roster")

    def back_to(staff_id: str, back: str) -> str:
        return back if back.startswith(f"/staff/{staff_id}/") and "//" not in back else f"/staff/{staff_id}/dashboard"

    @app.post("/staff/{staff_id}/presence")
    def presence(staff_id: str, action: str = Form(...), back: str = Form("")):
        """FR-041, BR-025 (D-167, proposed): "Step away" keeps her cases and gives her no new one; "I'm back" ends it.
        D-169 (proposed, research R19): no "Start shift" action any more (422) — her first request starts her shift."""
        staff(staff_id)
        try:
            if action == "away":
                assigning.away(conn, staff_id, clock.now())
            elif action == "back":
                assigning.back(conn, staff_id, clock.now())
            else:
                raise HTTPException(422, "Unknown action")
        except actions.ActionError as e:
            raise HTTPException(e.status, e.message)
        return RedirectResponse(back_to(staff_id, back), status_code=303)

    def end_shift_page(request: Request, me: dict, error: str = "", values: dict | None = None, status_code: int = 200):
        rows = [r for r in queue.list_cases(conn, None, viewer=me["staff_id"], order=queue.PRIORITY, scope=queue.OWN)
                if r["status"] in queue.OPEN]
        response = page(request, "staff_end_shift.html", me=me, rows=rows, error=error, values=values or {},
                        badge=notices.count(conn, me["staff_id"], me["role"]), nav="end_shift")
        response.status_code = status_code
        return response

    def nurse_on_shift(staff_id: str) -> dict:
        me = staff(staff_id)
        if me["role"] != "Nurse":
            raise HTTPException(403, "Only a nurse can do this")
        if not me["on_duty"]:
            raise HTTPException(403, "You are not on shift: you can only view cases")
        return me

    @app.get("/staff/{staff_id}/end-shift", response_class=HTMLResponse)
    def end_shift_form(request: Request, staff_id: str):
        """FR-041, BR-025 (D-167, proposed): a handover note for each open case she holds, then "End shift"."""
        return end_shift_page(request, nurse_on_shift(staff_id))

    @app.post("/staff/{staff_id}/end-shift")
    async def end_shift(request: Request, staff_id: str):
        """BR-025: refused (422, nothing written) while a note is missing or too long, and (409, D-169 R11) when nobody can
        take her cases over — both shown on the page; then she is Off and each open case goes on with her note (BR-023,
        "Shift end")."""
        me = nurse_on_shift(staff_id)
        form = await request.form()
        ids = assigning.open_case_ids(conn, staff_id)
        values = {c: tuple(str(form.get(f"{k}_{c}") or "") for k in ("status", "done", "next")) for c in ids}
        try:
            assigning.end_shift(conn, staff_id, clock.now(), values)
        except actions.ActionError as e:
            if e.status not in (409, 422):
                raise HTTPException(e.status, e.message)
            return end_shift_page(request, me, error=e.message, values=values, status_code=e.status)
        return RedirectResponse(f"/staff/{staff_id}/cases?status=All", status_code=303)

    @app.post("/staff/{staff_id}/cases/{case_id}/instructions")
    async def save_instruction(request: Request, staff_id: str, case_id: str):
        """CLI FR-025 (doctor only, BR-001, BR-006)."""
        staff(staff_id)
        case = in_care(staff_id, case_id)                                      # BR-010 (BUG-29)
        form = await request.form()
        try:
            instructions.save_instruction(conn, case["user_id"], staff_id, clock.now(), form.get("metric") or "",
                                          note=form.get("note"), template_id=form.get("template_id") or None,
                                          custom_text=form.get("custom_text"), keep="template_id" not in form and "custom_text" not in form)
        except actions.ActionError as e:
            raise HTTPException(e.status, e.message)
        audit.acted(conn, staff_id, "instruction", case_id, clock.now())       # D-174 (proposed)
        return RedirectResponse(f"/staff/{staff_id}/cases/{case_id}", status_code=303)

    @app.post("/staff/{staff_id}/cases/{case_id}/guidance")
    async def guidance(request: Request, staff_id: str, case_id: str):
        form = await request.form()
        text = (form.get("custom_text") or "").strip()
        if form.get("invite"):                                                 # D-201: the visit he asks for is a line of his answer
            text += f"\nHẹn khám: {invited(form)}"
        return act(staff_id, case_id, actions.send_guidance, done="guidance",
                   template_id=form.get("template_id") or None, custom_text=text or None)

    call_routes.register(app, conn, page, staff, nurse_on_shift)               # D-219 (proposed)
