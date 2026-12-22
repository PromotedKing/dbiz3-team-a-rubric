"""D-130 – D-132 (proposed, 19/12/2026): shifts, hand back, who answers for a free case, the doctor on duty taking over an
urgent case, time limits by level from RESPONSE_RULE, workload in the assign form, time until a nurse takes the case.

spec-CLI BR-017 – BR-022, FR-032 – FR-037. Seed roster: day 07:00 – 19:00 (Trần Thị B, the head nurse Hoàng Thị Yến, the
boundary nurse), night 19:00 – 07:00 (Lê Thị Hạnh). NOW = Sunday 27/09/2026 10:00.
D-167 (proposed, spec-CLI v1.13.0): cases are assigned at once (BR-023), move when nobody acknowledges them (BR-024) and
are handed over at a shift end (BR-025); "free" in BR-020 reads "not acknowledged". `boundary_case` is Trần Thị B's.
"""
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta

import pytest

from mb360 import clock, kpi, ui
from mb360.cli import actions, assign, duty, queue
from tests.cli_helpers import (NOW, RPT010, assignments, case_by_code, case_row, make_away, make_present, new_case,
                               open_boundary_case, reply, start_shift)
from tests.integration.helpers import vi

NIGHT = NOW.replace(hour=20)


@contextmanager
def at(when):
    clock.set(when)
    try:
        yield
    finally:
        clock.reset()


def shift(days, start, end):
    return {"weekdays": days, "start_time": start, "end_time": end}


# ---------------------------------------------------------------- roster (BR-019)

def test_a_shift_covers_its_hours_and_a_night_shift_runs_past_midnight():
    sunday, monday = datetime(2026, 9, 27), datetime(2026, 9, 28)
    day = shift("1234567", "07:00", "19:00")
    assert duty.covers(day, sunday.replace(hour=7)) and not duty.covers(day, sunday.replace(hour=19))
    night = shift("7", "19:00", "07:00")                                   # starts on Sunday only
    assert duty.covers(night, sunday.replace(hour=23)) and duty.covers(night, monday.replace(hour=6, minute=59))
    assert not duty.covers(night, monday.replace(hour=7)) and not duty.covers(night, monday.replace(hour=23))
    assert not duty.covers(shift("123456", "07:00", "19:00"), sunday.replace(hour=10))


def test_the_seed_roster_has_day_and_night_nurses(db, staff_id):
    names = lambda when: {r["full_name"] for r in duty.nurses_on_shift(db, when) if len(r["full_name"]) < 40}
    assert names(NOW) == {"Trần Thị B", "Hoàng Thị Yến"}
    assert names(NIGHT) == {"Lê Thị Hạnh"}
    assert duty.head_nurse_on_shift(db, NOW)["full_name"] == "Hoàng Thị Yến"
    assert duty.head_nurse_on_shift(db, NIGHT) is None
    assert actions.staff_info(db, staff_id("Lê Thị Hạnh"))["on_duty"] == 0
    assert actions.staff_info(db, staff_id("Lê Thị Hạnh"))["shift"] == "19:00 – 07:00"


def test_a_nurse_on_duty_flag_is_refused_by_the_schema(db, staff_id):
    with pytest.raises(Exception):
        db.execute("UPDATE STAFF SET on_duty = 1 WHERE staff_id = ?", (staff_id("Trần Thị B"),))


# ---------------------------------------------------------------- hand back, shift end (BR-019), who answers (BR-018)

def test_hand_back_frees_the_case_and_another_nurse_takes_it(db, staff_id, boundary_case):
    """D-167 (BR-019 amended): handing back gives the case at once to another nurse present (BR-023) — here the head
    nurse, the only other one (the boundary nurse is Away)."""
    first, head = staff_id("Trần Thị B"), staff_id("Hoàng Thị Yến")
    actions.mark_viewed(db, boundary_case, first, NOW)
    assert "hand_back" in actions.allowed(db, boundary_case, first)
    with pytest.raises(actions.ActionError) as e:
        actions.hand_back(db, boundary_case, head, NOW)                     # only the nurse who holds it
    assert e.value.status == 409
    actions.hand_back(db, boundary_case, first, NOW)
    row = case_row(db, boundary_case)
    assert (row["status"], row["claimed_by"], row["claimed_at"]) == ("Viewed", head, "2026-09-27 10:00")
    assert assignments(db, boundary_case)[-1]["reason"] == "Handed back"
    assert "take" not in actions.allowed(db, boundary_case, head) and "acknowledge" in actions.allowed(db, boundary_case, head)


def test_when_her_shift_ends_her_case_is_free_and_the_night_nurse_takes_it(db, staff_id, boundary_case):
    """D-167 (BR-025): her shift ended at 19:00 without "End shift": at the next read her open case is assigned, at
    19:00 and with no note, to the night nurse. D-169 (R4, R15): B answered the mother, so nothing else moves it before;
    the night nurse then has `take_within_min` to acknowledge it (read at 19:05)."""
    day_nurse, night_nurse = staff_id("Trần Thị B"), staff_id("Lê Thị Hạnh")
    start_shift(db, night_nurse, NOW.replace(hour=19))                         # D-168: the night nurse starts on time
    actions.mark_viewed(db, boundary_case, day_nurse, NOW)
    reply(db, boundary_case, day_nurse)
    evening = NOW.replace(hour=19, minute=5)
    with at(evening):
        assert assign.settle_all(db, evening) >= 1
        case = actions._case(db, boundary_case)
        assert actions.holder(db, case) == night_nurse and actions.last_holder_left(db, case) is None
        last = assignments(db, boundary_case)[-1]
        assert (last["reason"], last["assigned_at"], last["handover_status"]) == ("Shift end", "2026-09-27 19:00", None)
        assert actions.allowed(db, boundary_case, day_nurse) == set()        # off shift: view only
        assert "escalate" in actions.allowed(db, boundary_case, night_nurse)
        who = actions.accountable(db, case)
        assert (who["why"], who["name"]) == ("holder", "Lê Thị Hạnh")
        actions.escalate(db, boundary_case, night_nurse, NIGHT)
    assert case_row(db, boundary_case)["claimed_by"] == night_nurse


def test_a_free_case_is_answered_for_by_the_head_nurse_on_shift(db, staff_id, user_id, boundary_case):
    """D-167 (BR-018 amended): the nurse it is assigned to answers for it; a case is free only while no nurse is
    present, and then the head nurse present — or, with none, the doctor on duty — answers for it."""
    who = actions.accountable(db, actions._case(db, boundary_case))
    assert (who["why"], who["name"]) == ("holder", "Trần Thị B")
    make_away(db, staff_id("Trần Thị B"), "2026-09-27 09:00")
    make_away(db, staff_id("Hoàng Thị Yến"), "2026-09-27 09:00")
    case = new_case(db, user_id("tci-000126"), NOW)
    who = actions.accountable(db, actions._case(db, case))
    assert (who["why"], who["name"]) == ("doctor_on_duty", "Vũ Minh Hải")


# ---------------------------------------------------------------- the doctor on duty takes over (BR-020)

def _free_urgent(db):
    """D-167 (BR-020 amended): "free" reads "not acknowledged" — seed C9 / C10 are B's and not acknowledged."""
    return [r for r in queue.list_cases(db) if r["level"] == queue.URGENT and not r["acknowledged"]
            and r["status"] in ("Not viewed", "Viewed")]


def test_the_doctor_on_duty_takes_over_a_late_urgent_case(db, staff_id):
    on_duty, other = staff_id("Vũ Minh Hải"), staff_id("Nguyễn Văn A")
    limit = duty.rules(db)["Urgent"]["doctor_after_min"]
    late = [r for r in _free_urgent(db) if r["waiting"] >= limit]
    assert late
    summary = queue.urgent_summary(db, actions.staff_info(db, on_duty))
    assert {r["case_id"] for r in late} <= {r["case_id"] for r in summary["takeover"]}
    case_id = late[0]["case_id"]
    with pytest.raises(actions.ActionError) as e:
        actions.take_over(db, case_id, other, NOW)                          # not the doctor on duty
    assert e.value.status == 403
    actions.take_over(db, case_id, on_duty, NOW)
    row = case_row(db, case_id)
    assert (row["status"], row["assigned_doctor_id"]) == ("Escalated to doctor", on_duty)
    roles = [r[0] for r in db.execute("SELECT role FROM CASE_STATUS_HISTORY WHERE case_id = ? AND changed_at = ?",
                                      (case_id, NOW.strftime("%Y-%m-%d %H:%M")))]
    assert roles and set(roles) == {"Doctor"}


def test_a_high_case_is_never_taken_over_by_the_doctor(db, staff_id, boundary_case):
    with pytest.raises(actions.ActionError) as e:
        actions.take_over(db, boundary_case, staff_id("Vũ Minh Hải"), NOW)
    assert e.value.status == 403


def test_the_doctor_limit_is_read_from_response_rule(db, staff_id):
    db.execute("UPDATE RESPONSE_RULE SET doctor_after_min = 1440 WHERE level = 'Urgent'")
    summary = queue.urgent_summary(db, actions.staff_info(db, staff_id("Vũ Minh Hải")))
    assert summary is None or summary["takeover"] == []


# ---------------------------------------------------------------- time limits by level (BR-017)

def test_an_assigned_case_not_accepted_in_time_returns_to_the_head_nurse(db, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), "fadedc75-d27b-5ef7-b51f-d633f8dca42d"     # the boundary nurse, back at work
    make_present(db, nurse)
    actions.assign(db, boundary_case, head, NOW, nurse)
    take = duty.rules(db)["High"]["take_within_min"]
    me = lambda: actions.staff_info(db, head)
    stalled = lambda: {r["case_id"] for r in (queue.urgent_summary(db, me()) or {}).get("stalled", [])}
    with at(NOW + timedelta(minutes=take - 1)):
        assert boundary_case not in stalled()
    with at(NOW + timedelta(minutes=take)):
        assert boundary_case in stalled()


def test_a_taken_case_with_no_guidance_in_time_returns_to_the_head_nurse(db, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    actions.mark_viewed(db, boundary_case, nurse, NOW)
    act = duty.rules(db)["High"]["act_within_min"]
    stalled = lambda: {r["case_id"] for r in (queue.urgent_summary(db, actions.staff_info(db, head)) or {}).get("stalled", [])}
    with at(NOW + timedelta(minutes=act)):
        assert boundary_case in stalled()
    template = db.execute("SELECT template_id FROM GUIDANCE_TEMPLATE LIMIT 1").fetchone()[0]
    actions.send_guidance(db, boundary_case, nurse, NOW + timedelta(minutes=5), template_id=template)
    with at(NOW + timedelta(minutes=act)):
        assert boundary_case not in stalled()


def test_the_take_limit_is_read_from_response_rule(db, staff_id):
    """D-167: a case given to B and not acknowledged past the take limit of its level is stalled. D-169 (R2): a Routine
    case given to B at 09:45 with no backup present waits for step (b) at 10:15, past its 10-minute take limit."""
    head = actions.staff_info(db, staff_id("Hoàng Thị Yến"))
    case = new_case(db, db.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = 'tci-000126'").fetchone()[0],
                    NOW.replace(hour=9, minute=45))
    assert case in {r["case_id"] for r in queue.urgent_summary(db, head)["stalled"]}
    db.execute("UPDATE RESPONSE_RULE SET take_within_min = 1440, act_within_min = 1440 WHERE level = 'Routine'")
    assert case not in {r["case_id"] for r in (queue.urgent_summary(db, head) or {}).get("stalled", [])}


def test_only_an_interrupting_level_counts(db, staff_id):
    nurse = actions.staff_info(db, staff_id("Trần Thị B"))
    summary = queue.urgent_summary(db, nurse)
    assert summary["interrupt"] == len(summary["urgent"]) > 0
    db.execute("UPDATE RESPONSE_RULE SET interrupts = 0 WHERE level = 'Urgent'")
    assert queue.urgent_summary(db, nurse)["interrupt"] == 0


# ---------------------------------------------------------------- workload and her nurse (FR-036, BR-022)

def test_the_assign_form_puts_her_nurse_first_with_the_open_counts(db, staff_id, assigned_mother, boundary_case):
    nurse = staff_id("Trần Thị B")
    second = open_boundary_case(db, assigned_mother)
    actions.mark_viewed(db, boundary_case, nurse, NOW)
    rows = queue.workload(db, queue.find(db, second))
    assert rows[0]["staff_id"] == nurse and rows[0]["her_nurse"] and rows[0]["total"] >= 1
    assert all(not r["her_nurse"] for r in rows[1:])
    assert queue.her_nurse(db, queue.find(db, second)) == "Trần Thị B"


# ---------------------------------------------------------------- time until a nurse takes the case (FR-032)

def test_time_to_take_is_measured_by_level(db, staff_id, boundary_case):
    before = kpi.care(db, NOW, 0)
    actions.mark_viewed(db, boundary_case, staff_id("Trần Thị B"), NOW)
    after = kpi.care(db, NOW, 0)
    assert after["taken_p50"] is not None
    assert set(after["taken_by_level"]) == {"Urgent", "High", "Routine"}
    assert after["taken_by_level"]["High"]["limit"] == duty.rules(db)["High"]["take_within_min"]
    assert after["taken_by_level"]["High"]["counted"] >= before["taken_by_level"]["High"]["counted"]


# ---------------------------------------------------------------- pages

def test_case_page_hand_back_and_who_answers(client, staff_id, boundary_case):
    """D-167: the case is assigned to her; she acknowledges it. D-171 (proposed): the page has no "Hand back" button,
    the server action stays (BR-019) and gives the case to the other nurse present."""
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert vi("Assigned to you") in page and f"/cases/{boundary_case}/acknowledge" in page
    assert client.post(f"/staff/{nurse}/cases/{boundary_case}/acknowledge").status_code == 303
    assert vi("Hand back") not in client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert client.post(f"/staff/{nurse}/cases/{boundary_case}/hand-back").status_code == 303
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert vi("Hand back") not in page and 'data-blocked="taken"' in page
    assert vi("Assigned to: {name}", name="Hoàng Thị Yến") in page


def test_head_nurse_assign_form_shows_open_counts(client, staff_id, boundary_case):
    page = client.get(f"/staff/{staff_id('Hoàng Thị Yến')}/cases/{boundary_case}").text
    assert "data-open=" in page and vi("{n} open", n=0) in page


def test_the_doctor_on_duty_sees_take_over_and_the_banner(client, db, staff_id):
    doctor = staff_id("Vũ Minh Hải")
    case_id = [r for r in _free_urgent(db) if r["waiting"] >= duty.rules(db)["Urgent"]["doctor_after_min"]][0]["case_id"]
    page = client.get(f"/staff/{doctor}/cases").text
    assert f'data-row-case="{case_id}"' in page and 'data-interrupt="' in page and "/static/staff.js" in page
    page = client.get(f"/staff/{doctor}/cases/{case_id}").text
    assert "data-take-over" in page and vi("Accept case") in page                              # D-184 (proposed)
    assert client.post(f"/staff/{doctor}/cases/{case_id}/take-over").status_code == 303
    assert case_row(db, case_id)["status"] == "Escalated to doctor"


def test_measures_show_time_to_take(client, staff_id):
    page = client.get(f"/staff/{staff_id('Trần Thị B')}/metrics").text
    assert vi("All cases: taken by a nurse") in page and 'data-taken-level="Urgent"' in page


# ---------------------------------------------------------------- case flow UI (19/12/2026)

def test_waiting_time_reads_in_days_from_two_days_on():
    from mb360.cli.routes import waited
    assert waited(55) == ui.t("{m} min", m=55)
    assert waited(26 * 60 + 47) == ui.t("{h} h {m} min", h=26, m=47)          # S-061 mockup
    assert waited(199 * 60 + 12) == ui.t("{d} days {h} h", d=8, h=7)          # not "199 h 12 min"


def test_banner_has_one_line_per_mother_and_skips_the_open_case(db, staff_id):
    nurse = actions.staff_info(db, staff_id("Trần Thị B"))
    summary = queue.urgent_summary(db, nurse)
    mothers = [line["mother"] for line in summary["listed"]]
    assert len(mothers) == len(set(mothers))
    first = summary["listed"][0]["case_id"]
    skipped = queue.urgent_summary(db, nurse, skip=first)
    assert skipped["interrupt"] == summary["interrupt"]                      # the title count stays whole (BR-021)
    assert all(first != r["case_id"] for k in ("urgent", "high", "takeover", "unowned_late", "stalled") for r in skipped[k])


def test_case_page_shows_the_owner_chip_and_what_was_done(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    base = f"/staff/{nurse}/cases/{boundary_case}"
    assert 'owner-chip mine' in client.get(base).text                       # D-167: assigned to her at once
    r = client.post(f"{base}/take")                                          # on her own case: acknowledges it
    assert r.headers["location"] == f"{base}?done=take"
    page = client.get(r.headers["location"]).text
    assert 'owner-chip mine' in page and ui.t("Assigned to you") in page and 'data-acknowledged="1"' in page
    assert 'data-done="take"' in page and "data-undo" not in page            # D-171: no hand back, so no undo
    r = client.post(f"{base}/hand-back")
    page = client.get(r.headers["location"]).text
    assert 'data-done="hand_back"' in page and "data-undo" not in page       # it went to another nurse: no undo


# ---------------------------------------------------------------- case flow UI, part 2 (D-134, 19/12/2026)

def test_shift_end_carries_on_through_back_to_back_shifts(db, staff_id):
    assert duty.shift_end(db, staff_id("Trần Thị B"), NOW) == NOW.replace(hour=19)
    assert duty.shift_end(db, staff_id("Lê Thị Hạnh"), NOW) is None                 # not on shift
    rows = [shift("1234567", "07:00", "19:00"), shift("1234567", "19:00", "07:00")]
    db.execute("DELETE FROM STAFF_SHIFT WHERE staff_id = ?", (staff_id("Lê Thị Hạnh"),))
    for i, r in enumerate(rows):
        db.execute("INSERT INTO STAFF_SHIFT (shift_id, staff_id, weekdays, start_time, end_time, checkin_grace_min) "
                   "VALUES (?, ?, ?, ?, ?, (SELECT MIN(checkin_grace_min) FROM STAFF_SHIFT))",
                   (str(uuid.uuid4()), staff_id("Lê Thị Hạnh"), r["weekdays"], r["start_time"], r["end_time"]))
    assert duty.shift_end(db, staff_id("Lê Thị Hạnh"), NOW) is None                 # day then night, every day: no end


def test_list_tabs_split_mine_and_free(client, db, staff_id, user_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    assert client.post(f"/staff/{nurse}/cases/{boundary_case}/take").status_code == 303
    make_away(db, nurse, "2026-09-27 09:00")                                 # D-167: a case is free only while no
    make_away(db, staff_id("Hoàng Thị Yến"), "2026-09-27 09:00")             # nurse is present
    new_case(db, user_id("tci-000126"), NOW)
    own = {r["case_id"] for r in queue.list_cases(db, None, viewer=nurse, scope=queue.OWN)}
    free = {r["case_id"] for r in queue.list_cases(db, None, viewer=nurse, scope=queue.FREE)}
    assert boundary_case in own and boundary_case not in free
    assert all(r["claimed_by"] is None and r["status"] in ("Not viewed", "Viewed")
               for r in queue.list_cases(db, None, viewer=nurse, scope=queue.FREE))
    page = client.get(f"/staff/{nurse}/cases", params={"scope": "free", "status": "All"}).text
    assert "case-tabs" not in page and "data-row-take" not in page          # D-171: a nurse's list is hers only
    head = staff_id("Hoàng Thị Yến")
    page = client.get(f"/staff/{head}/cases", params={"scope": "free", "status": "All"}).text
    assert 'data-scope="free"' in page and page.count("data-row-case=") == len(free)      # D-183: a filter of her list
    assert "data-row-take" in client.get(f"/staff/{head}/assign").text      # she takes a free case where she gives cases


def test_assign_page_is_the_head_nurses_and_stays_after_assigning(client, db, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    assert client.get(f"/staff/{nurse}/assign").status_code == 403
    late = new_case(db, db.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = 'tci-000126'").fetchone()[0],
                    NOW.replace(hour=9, minute=45))      # D-169: B's, not acknowledged in time, before step (b) (stalled)
    page = client.get(f"/staff/{head}/assign").text
    assert f'data-need="{late}"' in page and f'data-nurse="{nurse}"' in page
    r = client.post(f"/staff/{head}/cases/{late}/assign", data={"nurse_id": head, "back": "assign"})
    assert r.headers["location"] == f"/staff/{head}/assign?done=assign&given={late}"
    assert case_row(db, late)["claimed_by"] == head


def test_case_page_shows_its_history(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    client.post(f"/staff/{nurse}/cases/{boundary_case}/take")
    page = client.get(f"/staff/{nurse}/cases/{boundary_case}").text
    assert "data-timeline" in page and vi("Case opened") in page and vi("Taken by a nurse") in page


def test_end_of_shift_reminder_when_she_still_holds_cases(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    client.post(f"/staff/{nurse}/cases/{boundary_case}/take")
    reply(db, boundary_case, nurse)                     # D-169 (R4): answered, so it stays hers until her shift ends
    assert "data-shift-notice" not in client.get(f"/staff/{nurse}/cases").text      # 10:00, shift ends 19:00
    with at(NOW.replace(hour=18, minute=50)):
        page = client.get(f"/staff/{nurse}/cases").text
    held = assign.open_cases(db, nurse)                                              # D-167: with seed C9 / C10
    assert f'data-shift-notice="{held}"' in page and vi("On shift until {time}", time="19:00") in page
    assert f'href="/staff/{nurse}/end-shift"' in page                                # BR-025: hand them over with a note


def test_doctor_on_duty_accepts_an_urgent_case_from_his_list(client, db, staff_id):
    doctor = actions.staff_info(db, staff_id("Vũ Minh Hải"))
    with at(NIGHT):                                                    # no head nurse; Hạnh on shift
        db.execute("DELETE FROM STAFF_SHIFT")                          # nobody on shift: every free urgent case may be taken over
        page = client.get(f"/staff/{doctor['staff_id']}/cases").text
    assert 'data-kind="accept"' in page and "data-take-over" in page                           # D-184: no separate tab


def test_mother_sees_who_looks_after_her_report(client, db, staff_id, boundary_case):
    row = db.execute("SELECT user_id, metric_report_id FROM CARE_CASE WHERE case_id = ?", (boundary_case,)).fetchone()
    url = f"/m/{row['user_id']}/reports/{row['metric_report_id']}"
    assert 'data-care="waiting"' in client.get(url).text
    client.post(f"/staff/{staff_id('Trần Thị B')}/cases/{boundary_case}/take")
    page = client.get(url).text
    assert 'data-care="nurse"' in page and vi("Nurse {name} is looking after your report.", name="Trần Thị B") in page
