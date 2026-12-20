"""Shared helpers for the CLI tests (feature specs/002-cli-core)."""
from datetime import datetime

from mb360.alr import cases, reports

NOW = datetime(2026, 9, 27, 10, 0)


def open_boundary_case(db, user):
    """A new above-threshold report with its initial clinical history.

    D-139 (proposed): like the seed cases C9 / C10 — assigned at 07:02 (BR-023), moved on because nobody acknowledged it
    (BR-024), and given to Trần Thị B by the head nurse at 09:55 (BR-015). D-141 (proposed, research R3, R15): that move
    starts the clock again — at NOW it is B's, not acknowledged, with 5 of her `take_within_min` (High: 10) left: the
    tests below act as B, the nurse in charge of it."""
    from mb360.cli import assign
    submitted = NOW.replace(hour=7, minute=2)
    report = reports.store_report(db, user, {
        "metric": "Blood pressure",
        "systolic": "140",
        "diastolic": "90",
        "measured_at": "2026-09-27T07:00",
        "symptoms": ["Other"],
        "other_symptom_text": "x" * 100,
    }, submitted)
    case = cases.open_case(db, user, report["report_id"], "Metric report", submitted)
    db.commit()
    given = NOW.replace(hour=9, minute=55)
    assign.settle(db, case, given)
    nurse, head = (db.execute("SELECT staff_id FROM STAFF WHERE full_name = ?", (n,)).fetchone()[0]
                   for n in ("Trần Thị B", "Hoàng Thị Yến"))
    if db.execute("SELECT claimed_by FROM CARE_CASE WHERE case_id = ?", (case,)).fetchone()[0] != nurse:
        assign.record(db, case, nurse, given, assign.HEAD_NURSE, by=head)
    db.commit()
    return case


def case_by_code(db, report_code):
    return db.execute("""SELECT c.case_id FROM CARE_CASE c JOIN METRIC_REPORT r ON r.report_id = c.metric_report_id
                         WHERE r.report_code = ?""", (report_code,)).fetchone()[0]


def case_row(db, case_id):
    return db.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()


def history(db, case_id):
    return {r["status"]: r for r in db.execute("SELECT * FROM CASE_STATUS_HISTORY WHERE case_id = ?", (case_id,))}


def written(db):
    return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("CASE_STATUS_HISTORY", "STAFF_RESPONSE")} | {
        "case_states": tuple(db.execute("SELECT case_id, status, assigned_doctor_id, closed_at FROM CARE_CASE ORDER BY case_id"))}


def a_template(db):
    return db.execute("SELECT template_id FROM GUIDANCE_TEMPLATE WHERE is_default = 0 ORDER BY title LIMIT 1").fetchone()[0]


# Seed cases used by the tests (data/seed/seed-report.md)
RPT010 = "BC-0927-022"   # U01 symptom report, Not viewed, not escalated
RPT004 = "BC-0926-011"   # U04, C4, Escalated to doctor, assigned Nguyễn Văn A
RPT002 = "BC-0926-015"   # U01 (Lan), Resolved; U01 has Self-entered metrics


def reply(db, case_id, staff_id, at=NOW):
    """D-123 (QA BUG-33): a case is closed only after a reply to the mother."""
    from mb360.cli import actions
    actions.send_guidance(db, case_id, staff_id, at, custom_text="Mẹ nghỉ ngơi và đo lại sau 15 phút.")


def open_symptom_case(db, user, symptom="Palpitations"):
    """A new symptom report with its case; "Palpitations" is not an alarm sign, so a nurse may close it (D-123).
    D-141 (proposed): sent at 09:45, so at NOW its nurse still holds it (Routine `act_within_min` 30 runs to 10:15)."""
    submitted = NOW.replace(hour=9, minute=45)
    report = reports.store_report(db, user, {"metric": "Symptom", "measured_at": "2026-09-27T09:45", "symptoms": [symptom]}, submitted)
    case = cases.open_case(db, user, report["report_id"], "Symptom", submitted)
    db.commit()
    return case


def mild_case(db):
    """RPT010's mother (Lan) with a symptom that is not an alarm sign: RPT010 itself has one, so only a doctor closes it."""
    user = db.execute("SELECT user_id FROM METRIC_REPORT WHERE report_code = ?", (RPT010,)).fetchone()[0]
    return open_symptom_case(db, user)


# ---------------------------------------------------------------- D-139 (proposed): automatic assignment (013-cli-auto-assign)

def set_now(at):
    """Move the app clock (pages, banner, lazy moves); the db fixture puts it back after the test."""
    from mb360 import clock
    clock.set(at)


def assignments(db, case_id):
    """CASE_ASSIGNMENT rows of a case, oldest first, with the nurse's name."""
    return db.execute("""SELECT a.*, s.full_name AS name FROM CASE_ASSIGNMENT a LEFT JOIN STAFF s ON s.staff_id = a.staff_id
                         WHERE a.case_id = ? ORDER BY a.assigned_at, a.rowid""", (case_id,)).fetchall()


def present_nurses(db, at):
    from mb360.cli import assign
    return sorted(n["full_name"] for n in assign.nurses_present(db, at))


def new_case(db, user, at, symptom="Palpitations"):
    """A symptom report and its case created at `at` ("Palpitations": Routine; an alarm symptom such as
    "Severe abdominal pain": Urgent — BR-016)."""
    stamp = at.strftime("%Y-%m-%dT%H:%M")
    report = reports.store_report(db, user, {"metric": "Symptom", "measured_at": stamp, "symptoms": [symptom]}, at)
    case = cases.open_case(db, user, report["report_id"], "Symptom", at)
    db.commit()
    return case


def make_present(db, staff):
    """Remove an open Away row (the seed keeps the boundary nurse S06 Away from 07:00), so she is present on her shift."""
    db.execute("DELETE FROM STAFF_PRESENCE WHERE staff_id = ? AND until IS NULL", (staff,))
    db.commit()


def make_away(db, staff, since="2026-09-27 07:00"):
    """An open Away row: on shift, not present (BR-025)."""
    import uuid
    db.execute("INSERT INTO STAFF_PRESENCE (presence_id, staff_id, status, since, until) VALUES (?, ?, 'Away', ?, NULL)",
               (str(uuid.uuid4()), staff, since))
    db.commit()


def start_shift(db, staff, at):
    """D-140 (proposed, FR-044): the STAFF_PRESENCE On row "Start shift" writes — from `at` until the end of her time on
    shift (empty when her shifts never end within a week), so she is present (BR-025 as amended)."""
    import uuid
    from mb360.cli import duty
    end = duty.shift_end(db, staff, at)
    db.execute("INSERT INTO STAFF_PRESENCE (presence_id, staff_id, status, since, until) VALUES (?, ?, 'On', ?, ?)",
               (str(uuid.uuid4()), staff, at.strftime("%Y-%m-%d %H:%M"), end.strftime("%Y-%m-%d %H:%M") if end else None))
    db.commit()


def presence_rows(db, staff):
    """Her STAFF_PRESENCE rows, oldest first."""
    return db.execute("SELECT status, since, until FROM STAFF_PRESENCE WHERE staff_id = ? ORDER BY since, status",
                      (staff,)).fetchall()


def add_nurse(db, shifts=(("1234567", "07:00", "19:00"),), name="Đỗ Thị Thử"):
    """D-140: a test nurse (invented, data model §11) with her STAFF_SHIFT rows — by default the day shift every day, not
    started; the grace is copied from the seed's rows, never written here."""
    import uuid
    nurse = str(uuid.uuid4())
    db.execute("INSERT INTO STAFF (staff_id, full_name, role, login_account, availability, on_duty, is_head_nurse, "
               "max_load) VALUES (?, ?, 'Nurse', ?, NULL, 0, 0, 16)", (nurse, name, f"nurse.{nurse[:8]}"))
    for weekdays, start, end in shifts:
        db.execute("INSERT INTO STAFF_SHIFT SELECT ?, ?, ?, ?, ?, MIN(checkin_grace_min) FROM STAFF_SHIFT",
                   (str(uuid.uuid4()), nurse, weekdays, start, end))
    db.commit()
    return nurse


def set_grace(db, staff, minutes):
    db.execute("UPDATE STAFF_SHIFT SET checkin_grace_min = ? WHERE staff_id = ?", (minutes, staff))
    db.commit()
