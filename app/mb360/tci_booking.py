"""Appointment storage and routes for the simulated TCI host."""
import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, time, timedelta

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse

from . import clock, tci_feed, visit_plan
from .acc import entry

TABLE = tci_feed.APPOINTMENTS
FACILITY = "Bệnh viện Thu Cúc"
SPECIALTY = "Sản khoa"
FEE = 300_000  # Illustrative only
STAMP = "%Y-%m-%d %H:%M"
START, END = time(7), time(20)
# D-189 (proposed): the mother picks a frame of the day and the page keeps its earliest free slot; the last frame ends with END
FRAMES = ((7, 9), (9, 11), (11, 13), (13, 15), (15, 17), (17, 20))
REASONS = {"doctor": "Bác sĩ hẹn", "routine": "Khám định kỳ"}     # any other choice: the reason she types
SLOT_MIN = 30    # QA BUG-18 (D-122 proposed, APT owner / hospital to confirm): one visit per 30-minute slot
DDL = f"""CREATE TABLE IF NOT EXISTS {TABLE} (
    appointment_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, facility TEXT NOT NULL,
    doctor_id TEXT, specialty TEXT NOT NULL, reason TEXT NOT NULL, appointment_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Pending','Confirmed','Cancelled','Completed')),
    estimated_fee INTEGER, reminder_at TEXT, reminder_enabled INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL, cancelled_at TEXT, visit_id TEXT UNIQUE
)"""


def slot_picker(conn, user_id, now, chosen_day=""):
    """D-181, D-189 (proposed): the booking screen offers the frames of the day picked in the calendar, each with its
    30-minute slots, and the slots already taken by the mother or by each doctor, so the page keeps the earliest free
    slot of a frame and strikes out a full one; the first of the next 14 days with a free slot is picked for her.
    The server still checks the slot on confirm (409); the chosen day from a doctor's request is always in the list."""
    days = [now.date() + timedelta(days=n) for n in range(15)]
    try:
        asked = datetime.strptime(chosen_day, "%Y-%m-%d").date()
        if asked not in days and asked >= now.date():    # kept even out of range, so its error shows on it
            days.append(asked)
    except ValueError:
        pass
    times = []
    t = datetime.combine(now.date(), START)
    while t.time() <= END:
        times.append(t.strftime("%H:%M"))
        t += timedelta(minutes=SLOT_MIN)
    frames = [{"label": f"{a}h - {b}h", "times": [t for t in times if a <= int(t[:2]) < b or (b == END.hour and t == times[-1])]}
              for a, b in FRAMES]
    conn.execute(DDL)
    taken = {"mine": [], "doctors": {}}
    for row in conn.execute(f"SELECT user_id, doctor_id, appointment_at FROM {TABLE} WHERE status IN ('Pending','Confirmed') AND appointment_at > ?",
                            (now.strftime(STAMP),)):
        if row["user_id"] == user_id:
            taken["mine"].append(row["appointment_at"])
        if row["doctor_id"]:
            taken["doctors"].setdefault(row["doctor_id"], []).append(row["appointment_at"])
    return {"days": [{"iso": d.isoformat()} for d in days],
            "last_day": (now.date() + timedelta(days=30)).isoformat(),
            "times": times, "frames": frames, "taken": taken, "now": now.strftime(STAMP)}


def same_day_slot(now):
    """Keep the 16:00 example in the morning and the appointment in hours."""
    preferred = now.replace(hour=16, minute=0, second=0, microsecond=0)
    close = now.replace(hour=20, minute=0, second=0, microsecond=0)
    return min(close, max(preferred, now + timedelta(hours=1)))


def install(conn, now):
    conn.execute(DDL)
    for visit in conn.execute("SELECT visit_id,user_id,visit_date,facility,visit_type FROM VISIT"):
        at = f"{visit['visit_date']} 09:00"
        conn.execute(f"""INSERT OR IGNORE INTO {TABLE}
                        (appointment_id,user_id,facility,specialty,reason,appointment_at,status,created_at,visit_id)
                        VALUES (?,?,?,?,?,?,'Completed',?,?)""",
                     (str(uuid.uuid5(uuid.NAMESPACE_URL, f"tci-visit/{visit['visit_id']}")), visit["user_id"],
                      visit["facility"], SPECIALTY, visit["visit_type"], at, at, visit["visit_id"]))
    for row in conn.execute(f"SELECT * FROM {tci_feed.TABLE} WHERE next_appointment IS NOT NULL"):
        at = row["next_appointment"]
        # Lan's historical feed entry already has a completed VISIT.
        if conn.execute("SELECT 1 FROM VISIT WHERE user_id=? AND visit_date=?",
                        (row["user_id"], at[:10])).fetchone() and at < now.strftime(STAMP):
            continue
        doctor = conn.execute("""SELECT doctor_id FROM PATIENT_ASSIGNMENT WHERE user_id=? AND valid_from<=?
                                 AND (valid_to IS NULL OR valid_to>=?) ORDER BY valid_from DESC LIMIT 1""",
                              (row["user_id"], at[:10], at[:10])).fetchone()
        conn.execute(f"""INSERT OR IGNORE INTO {TABLE}
                        (appointment_id,user_id,facility,doctor_id,specialty,reason,appointment_at,status,created_at,reminder_at,reminder_enabled)
                        VALUES (?,?,?,?,?,?,?,'Confirmed',?,?,1)""",
                     (str(uuid.uuid5(uuid.NAMESPACE_URL, f"tci-upcoming/{row['user_id']}")), row["user_id"],
                      row["appointment_place"], doctor[0] if doctor else None, SPECIALTY, "Khám thai", at, now.strftime(STAMP),
                      (datetime.fromisoformat(at).date() - timedelta(days=1)).isoformat() + " 00:00"))
    conn.commit()


class FieldError(HTTPException):
    """A booking form value that is not accepted, with the field it belongs to (QA BUG-26: shown at the field)."""
    def __init__(self, field: str, message: str):
        super().__init__(422, message)
        self.field = field


def register(app, conn, page):
    key = secrets.token_bytes(32)

    def remember(response, user):
        response.set_cookie("tci_demo_account", f"{user}.{signed(user)}", httponly=True,
                            samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    def signed_in(request):
        """The account chosen on the sign-in screen of the simulated TCI app (D-208), or None."""
        cookie = request.cookies.get("tci_demo_account", "")
        user, _, signature = cookie.partition(".")
        if user and hmac.compare_digest(signed(user), signature):
            return conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id=?", (user,)).fetchone()
        return None

    def account(request):
        return signed_in(request) or tci_feed.host_account(conn)

    def owner(request):
        user = account(request)
        if user is None:
            raise HTTPException(403, "Chưa có tài khoản TCI.")
        return user

    def doctors():
        return conn.execute("SELECT staff_id,full_name FROM STAFF WHERE role='Doctor' ORDER BY full_name").fetchall()

    def validate(data, now):
        try:
            when = datetime.strptime(f"{data['day']} {data['time']}", STAMP)
        except (KeyError, ValueError):
            raise FieldError("day", "Chọn ngày và giờ khám hợp lệ.")
        if when <= now or (when.date() - now.date()).days > 30 or not START <= when.time() <= END:
            raise FieldError("time", "Chọn giờ tương lai từ 07:00 đến 20:00 và trong vòng 30 ngày.")
        if when.minute % SLOT_MIN:
            raise FieldError("time", f"Chọn giờ theo khung {SLOT_MIN} phút, ví dụ 08:00 hoặc 08:30.")
        reason = REASONS.get(data.get("why")) or str(data.get("reason", "")).strip()
        if data.get("facility") != FACILITY or data.get("specialty") != SPECIALTY:
            raise FieldError("reason", "Kiểm tra cơ sở và chuyên khoa khám.")
        if not reason or len(reason) > 200:
            raise FieldError("reason", "Mẹ chọn lý do khám, hoặc ghi lý do trong 200 ký tự.")
        choices = doctors()
        # Lecturer review 09/12 (D-126, proposed): from Mẹ & Bé the specialty is always Obstetrics, so there is no
        # "choose by doctor / by specialty" step — the mother picks an obstetrician or "any obstetrician" (empty value).
        # "mode" is still read for an older form or link.
        mode = data.get("mode") or ("doctor" if data.get("doctor") else "specialty")
        if mode == "specialty" and choices:
            # the first one free at that time, else a second mother asking for "any" in the same frame is always refused
            conn.execute(DDL)
            busy = {r[0] for r in conn.execute(f"""SELECT doctor_id FROM {TABLE} WHERE appointment_at=?
                                                   AND status IN ('Pending','Confirmed')""", (when.strftime(STAMP),))}
            doctor = next((row for row in choices if row["staff_id"] not in busy), choices[0])
        elif mode == "doctor":
            doctor = next((row for row in choices if row["staff_id"] == data.get("doctor")), None)
        else:
            doctor = None
        if doctor is None:
            raise FieldError("doctor", "Chọn bác sĩ hợp lệ.")
        return when, reason, doctor

    def signed(payload):
        return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()

    def return_path(request, user):
        uid = user["user_id"]
        token = request.cookies.get(entry.COOKIE)
        expected = signed(f"mb360-return/{uid}/{token}")
        if entry.valid_session(conn, token, uid, clock.now()) and hmac.compare_digest(
            request.cookies.get("tci_mb360_return", ""), expected
        ):
            return f"/m/{uid}/appointments"
        return None

    @app.get("/tci/appointments")
    def appointments(request: Request, tab: str = "current", source: str = "", open: str = ""):
        if source == "mb360":
            token = request.cookies.get(entry.COOKIE)
            session_user = conn.execute("SELECT user_id FROM SESSION WHERE session_token=?", (token,)).fetchone()
            if session_user and entry.valid_session(conn, token, session_user[0], clock.now()):
                uid = session_user[0]
                known = tci_feed.appointment(conn, uid, open, clock.now())      # opened from a visit in Mẹ & Bé: straight to it
                response = remember(RedirectResponse(f"/tci/appointments/{known['appointment_id']}" if known else "/tci/appointments",
                                                     status_code=303), uid)
                response.set_cookie("tci_mb360_return", signed(f"mb360-return/{uid}/{token}"),
                                    httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
                return response
        user = owner(request)
        current, past = tci_feed.appointments(conn, user["user_id"], clock.now())
        history = tab == "history"
        return page(request, "tci_appointments.html", rows=past if history else current,
                    history=history, account=user, today=clock.now().date().isoformat(), return_path=return_path(request, user))

    @app.get("/tci/appointments/{appointment_id}")
    def appointment_detail(request: Request, appointment_id: str):
        row = tci_feed.appointment(conn, owner(request)["user_id"], appointment_id, clock.now())
        if row is None:
            raise HTTPException(404, "Không tìm thấy lịch hẹn.")
        return page(request, "tci_appointment_detail.html", row=row)

    @app.get("/tci/booking")
    def booking(request: Request, source: str = "", day: str = "", time: str = "", doctor: str = "",
                why: str = "", week: str = "", frame: str = ""):
        user = owner(request)
        token = request.cookies.get(entry.COOKIE)
        session_user = conn.execute("SELECT user_id FROM SESSION WHERE session_token=?", (token,)).fetchone()
        handoff = source == "mb360" and session_user and entry.valid_session(conn, token, session_user[0], clock.now())
        if handoff:
            user = conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id=?", (session_user[0],)).fetchone()
        response = page(request, "tci_booking.html", account=user, doctors=doctors(), facility=FACILITY,
                        specialty=SPECIALTY, fee=FEE, today=clock.now().date(), error=None,
                        picker=slot_picker(conn, user["user_id"], clock.now(), day),
                        form={k: v for k, v in (("day", day), ("time", time), ("doctor", doctor),     # QA BUG-11: a visit the doctor
                                                ("why", "doctor" if day else why)) if v},   # asked for
                        asked=" · ".join(filter(None, (tci_feed.show_day(day), next((f"{a}h - {b}h" for a, b in FRAMES if frame and time == f"{a:02}:00"), time)))),
                        routine=f"{'Muộn nhất tuần' if week == str(visit_plan.CONTACTS[0]) else 'Tuần'} {week}" if week.isdecimal() else "")
        if handoff:
            remember(response, user["user_id"])
            response.set_cookie("tci_mb360_return", signed(f"mb360-return/{user['user_id']}/{token}"),
                                httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
        return response

    def filled_form(request, user, data, status=200, error=None):
        return page(request, "tci_booking.html", status, account=user, doctors=doctors(), facility=FACILITY,
                    specialty=SPECIALTY, fee=FEE, today=clock.now().date(), form=data, error=error,
                    picker=slot_picker(conn, user["user_id"], clock.now(), str(data.get("day", ""))))

    def read_draft(form, user_id):
        payload = str(form.get("payload", ""))
        if not hmac.compare_digest(signed(payload), str(form.get("signature", ""))):
            raise HTTPException(400, "Xác nhận đặt lịch không hợp lệ.")
        draft = json.loads(payload)
        if draft["user"] != user_id:
            raise HTTPException(403, "Lịch hẹn không thuộc tài khoản hiện tại.")
        return draft

    @app.post("/tci/booking/edit")
    async def edit(request: Request):
        """D-189 (proposed): "Edit details" gives her choices back; the browser's Back sometimes lost them."""
        user = owner(request)
        return filled_form(request, user, read_draft(await request.form(), user["user_id"])["chosen"])

    @app.post("/tci/booking")
    async def preview(request: Request):
        user = owner(request)
        data = dict(await request.form())
        try:
            when, reason, doctor = validate(data, clock.now())
        except FieldError as e:                     # QA BUG-26 (D-121): the message at its field, what she typed kept
            return filled_form(request, user, data, 422, e)
        booked = {**data, "mode": "doctor", "doctor": doctor["staff_id"]}      # the doctor she sees on the next screen
        payload = json.dumps({"form": booked, "chosen": data, "user": user["user_id"], "id": str(uuid.uuid4())})
        return page(request, "tci_booking_confirm.html", account=user, payload=payload, signature=signed(payload),
                    when=when, doctor=doctor, reason=reason, facility=FACILITY, specialty=SPECIALTY, fee=FEE,
                    reminder_day=max(clock.now(), when - timedelta(days=1)).date(),
                    reminder_time=max(clock.now(), when - timedelta(days=1)).strftime("%H:%M"))

    @app.post("/tci/booking/confirm")
    async def confirm(request: Request):
        user = owner(request)["user_id"]
        form = await request.form()
        draft = read_draft(form, user)
        now = clock.now()
        conn.execute(DDL)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute(f"SELECT 1 FROM {TABLE} WHERE appointment_id=?", (draft["id"],)).fetchone():
                return RedirectResponse("/tci/appointments", status_code=303)
            when, reason, doctor = validate(draft["form"], now)
            at = when.strftime(STAMP)
            if conn.execute(f"""SELECT 1 FROM {TABLE} WHERE appointment_at=? AND status IN ('Pending','Confirmed')
                                AND (user_id=? OR doctor_id=?)""", (at, user, doctor["staff_id"])).fetchone():
                raise HTTPException(409, "Mẹ hoặc bác sĩ đã có lịch vào giờ này.")
            reminder_at = None
            enabled = form.get("reminder_enabled") == "on"
            if enabled:
                try:
                    reminder = datetime.strptime(f"{form.get('reminder_day')} {form.get('reminder_time')}", STAMP)
                except ValueError:
                    raise HTTPException(422, "Chọn ngày và giờ nhắc hợp lệ.")
                if not now <= reminder < when:
                    raise HTTPException(422, "Giờ nhắc phải từ hiện tại đến trước lịch khám.")
                reminder_at = reminder.strftime(STAMP)
            conn.execute(f"""INSERT INTO {TABLE} (appointment_id,user_id,facility,doctor_id,specialty,reason,
                             appointment_at,status,estimated_fee,reminder_at,reminder_enabled,created_at)
                             VALUES (?,?,?,?,?,?,?,'Confirmed',?,?,?,?)""",
                         (draft["id"], user, FACILITY, doctor["staff_id"], SPECIALTY, reason, at,
                          FEE, reminder_at, enabled, now.strftime(STAMP)))
        return RedirectResponse("/tci/appointments", status_code=303)

    @app.post("/tci/appointments/{appointment_id}/cancel")
    async def cancel(request: Request, appointment_id: str):
        user = owner(request)["user_id"]
        confirmed = (await request.form()).get("confirm") == "1"   # QA BUG-17 (D-121): only from the confirmation step
        now = clock.now().strftime(STAMP)
        with conn:
            exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name=? AND type='table'", (TABLE,)).fetchone()
            if not exists or not conn.execute(f"SELECT 1 FROM {TABLE} WHERE appointment_id=? AND user_id=?",
                                              (appointment_id, user)).fetchone():
                raise HTTPException(404, "Không tìm thấy lịch hẹn.")
            if not confirmed:
                raise HTTPException(422, "Hãy xác nhận trước khi hủy lịch.")
            changed = conn.execute(f"""UPDATE {TABLE} SET status='Cancelled',cancelled_at=?
                                    WHERE appointment_id=? AND user_id=? AND visit_id IS NULL
                                    AND status IN ('Pending','Confirmed') AND appointment_at>?""",
                                   (now, appointment_id, user, now))
            if not changed.rowcount:
                if conn.execute(f"SELECT status FROM {TABLE} WHERE appointment_id=?", (appointment_id,)).fetchone()[0] == "Cancelled":
                    return RedirectResponse("/tci/appointments?tab=history", status_code=303)   # already cancelled, e.g. on another device
                raise HTTPException(409, "Chỉ hủy được lịch tương lai chưa khám.")
        return RedirectResponse("/tci/appointments?tab=history", status_code=303)

    return account, signed_in, remember
