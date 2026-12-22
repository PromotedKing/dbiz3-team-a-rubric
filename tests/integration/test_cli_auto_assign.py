"""Automatic case assignment through the pages — spec-CLI v1.13.0 US-5, FR-038 – FR-042, BR-014, BR-019 – BR-026
(D-167, proposed); specs/013-cli-auto-assign/contracts/http-routes.md.

NOW = Sunday 27/09/2026 10:00: Trần Thị B and the head nurse Hoàng Thị Yến are present; the boundary nurse is Away;
Lê Thị Hạnh works nights. Lan (tci-000123) has two Urgent cases B holds (seed C9 / C10, not acknowledged)."""
import re
import pytest

from mb360.cli import assign
from tests.cli_helpers import (NOW, RPT010, assignments, case_by_code, case_row, make_away, make_present, new_case,
                               reply, set_now, start_shift)
from tests.integration.helpers import bp_form, latest_report, vi

S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"
ALARM = "Severe abdominal pain"


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


def report_case(client, db, user):
    """The mother sends a report through her form; its case."""
    assert client.post(f"/m/{user}/report", data=bp_form(150, 95, ["No symptoms"])).status_code == 303
    report = latest_report(db, user)["report_id"]
    return db.execute("SELECT case_id FROM CARE_CASE WHERE metric_report_id = ?", (report,)).fetchone()[0]


# ---------------------------------------------------------------- FR-038: assigned when it is created

def test_a_report_reaches_the_least_loaded_nurse_at_once(client, db, user_id):
    """US-5 scenario 1: the boundary nurse is back with no open case; B holds two."""
    make_present(db, S06)
    case = report_case(client, db, user_id("tci-000126"))
    rows = assignments(db, case)
    assert [(r["reason"], r["staff_id"]) for r in rows] == [("New case", S06)]
    assert case_row(db, case)["claimed_by"] == S06


def test_a_mothers_new_case_goes_to_her_nurse(client, db, user_id, b):
    """US-5 scenario 2: B holds Lan's open cases, so Lan's new report goes to B."""
    make_present(db, S06)
    case = report_case(client, db, user_id("tci-000123"))
    assert case_row(db, case)["claimed_by"] == b


def test_a_chatbot_hand_off_is_assigned_the_same_way(client, db, user_id, b):
    uid = user_id("tci-000126")
    r = client.post(f"/m/{uid}/chat", data={"text": "Em nhức đầu mấy hôm nay"})
    conv = r.headers["location"].rsplit("/", 1)[1]
    q = db.execute("SELECT message_id FROM CHAT_MESSAGE WHERE conversation_id = ? AND is_risk = 1", (conv,)).fetchone()[0]
    client.post(f"/m/{uid}/chat/{conv}/handoff/{q}", data={"choice": "connect", "share": "question"})
    case = db.execute("SELECT case_id FROM CARE_CASE WHERE chat_message_id = ?", (q,)).fetchone()[0]
    assert [(r["reason"], r["staff_id"]) for r in assignments(db, case)] == [("New case", b)]


def test_with_every_nurse_away_the_case_waits_with_nobody(client, db, user_id, b, yen):
    make_away(db, b, "2026-09-27 09:00")
    make_away(db, yen, "2026-09-27 09:00")
    case = report_case(client, db, user_id("tci-000126"))
    assert [(r["reason"], r["staff_id"]) for r in assignments(db, case)] == [("New case", None)]
    page = client.get(f"/staff/{b}/cases/{case}").text
    assert vi("Nobody assigned") in page and f"/cases/{case}/take\"" in page        # "Take case" only now


# ---------------------------------------------------------------- the pages name the nurse (FR-038, BR-014)

def test_the_list_and_the_case_page_name_the_nurse(client, db, user_id, b, yen):
    case = new_case(db, user_id("tci-000126"), NOW)
    mine = client.get(f"/staff/{b}/cases", params={"status": "All"}).text      # D-182: her list holds only the cases given to her
    assert vi("Every case given to you.") in mine and f'data-row-case="{case}" data-owner="{b}"' in mine
    ward = client.get(f"/staff/{yen}/cases", params={"status": "All", "scope": "all"}).text
    assert re.search(rf'data-row-case="{case}".*?data-owner="{b}"[^>]*>Trần Thị B', ward, re.S)
    page = client.get(f"/staff/{yen}/cases/{case}").text
    assert vi("Assigned to: {name}", name="Trần Thị B") in page and 'data-blocked="taken"' in page
    assert f"/cases/{case}/acknowledge" not in page and f"/cases/{case}/take\"" not in page


def test_another_nurse_can_only_look(client, db, user_id, yen):
    case = new_case(db, user_id("tci-000126"), NOW)
    before = len(assignments(db, case))
    assert client.post(f"/staff/{yen}/cases/{case}/acknowledge").status_code == 403
    assert client.post(f"/staff/{yen}/cases/{case}/escalate").status_code == 303            # 409 → shown as it is
    assert case_row(db, case)["status"] == "Not viewed" and len(assignments(db, case)) == before


# ---------------------------------------------------------------- FR-039: Acknowledge and the urgent pop-up

def test_acknowledge_from_the_case_page(client, db, user_id, b):
    case = new_case(db, user_id("tci-000126"), NOW)
    page = client.get(f"/staff/{b}/cases/{case}").text
    assert vi("Accept case") in page and "data-moves-in" in page
    take = db.execute("SELECT take_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()[0]   # D-169: 10
    assert vi("{t} left before it moves to a backup", t=vi("{m} min", m=take)) in page
    r = client.post(f"/staff/{b}/cases/{case}/acknowledge")
    assert r.status_code == 303 and r.headers["location"].endswith("?done=acknowledge")
    assert case_row(db, case)["status"] == "Viewed"
    assert assignments(db, case)[-1]["acknowledged_at"] == "2026-09-27 10:00"
    page = client.get(f"/staff/{b}/cases/{case}").text
    assert f"/cases/{case}/acknowledge" not in page and "data-moves-in" not in page


def test_the_urgent_pop_up_is_hers_until_she_acknowledges(client, db, user_id, b, yen):
    """Seed C9 / C10 are Urgent, B's, not acknowledged: the pop-up opens on her pages only."""
    c9 = case_by_code(db, RPT010)
    page = client.get(f"/staff/{b}/notifications").text
    assert "data-ack-popup" in page and vi("New urgent case assigned to you") in page
    assert f"/cases/{c9}/acknowledge" in page
    # D-182 (proposed): on "My work" and the Case list the same cases (both of Lan) stand first with one button, without the pop-up
    for path in ("dashboard", "cases"):
        page = client.get(f"/staff/{b}/{path}").text
        assert "data-ack-popup" not in page
        assert f'action="/staff/{b}/acknowledge"' in page and f'name="case_id" value="{c9}"' in page
    assert "data-ack-popup" not in client.get(f"/staff/{yen}/notifications").text
    for (case,) in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status = 'Not viewed'", (b,)).fetchall():
        assert client.post(f"/staff/{b}/cases/{case}/acknowledge").status_code == 303
    assert "data-ack-popup" not in client.get(f"/staff/{b}/notifications").text


def test_a_routine_case_opens_no_pop_up(client, db, user_id, b):
    for (case,) in db.execute("SELECT case_id FROM CARE_CASE WHERE claimed_by = ? AND status = 'Not viewed'", (b,)).fetchall():
        client.post(f"/staff/{b}/cases/{case}/acknowledge")
    new_case(db, user_id("tci-000126"), NOW)                                                 # Palpitations: Routine
    assert "data-ack-popup" not in client.get(f"/staff/{b}/notifications").text


# ---------------------------------------------------------------- FR-040, FR-042: moves and the assignment history

def test_a_case_nobody_acknowledges_moves_and_the_history_says_why(client, db, user_id, b, yen):
    make_present(db, S06)
    case = new_case(db, user_id("tci-000126"), NOW.replace(hour=9, minute=30), ALARM)
    set_now(NOW.replace(hour=9, minute=45))                 # D-169: Urgent 5 / 15 — read when step (b) fell due
    page = client.get(f"/staff/{yen}/cases/{case}").text                                   # read: moves written
    assert [(r["reason"], r["staff_id"], r["assigned_at"]) for r in assignments(db, case)] == [
        ("New case", S06, "2026-09-27 09:30"), ("Late", b, "2026-09-27 09:35"), ("Late", yen, "2026-09-27 09:45")]
    assert "data-case-assignments" in page and vi("Assignment history") in page
    assert page.count('data-reason="Late"') == 2 and vi("New case") in page and vi("Late") in page
    client.get(f"/staff/{yen}/cases/{case}")
    assert len(assignments(db, case)) == 3                                                  # read twice, written once


def test_the_doctors_board_keeps_two_columns(client, staff_id):
    page = client.get(f"/staff/{staff_id('Vũ Minh Hải')}/board").text                     # D-114 unchanged
    assert 'data-column="Escalated to doctor"' in page and 'data-column="Not viewed"' not in page


# ---------------------------------------------------------------- FR-041: Step away, I'm back, End shift

def test_step_away_and_back_from_the_header(client, db, user_id, b, yen):
    page = client.get(f"/staff/{b}/dashboard").text
    assert vi("Step away") in page and vi("End shift") in page
    r = client.post(f"/staff/{b}/presence", data={"action": "away", "back": f"/staff/{b}/cases"})
    assert r.status_code == 303 and r.headers["location"] == f"/staff/{b}/cases"
    assert not assign.present(db, b, NOW)
    case = new_case(db, user_id("tci-000126"), NOW)
    assert case_row(db, case)["claimed_by"] == yen                                         # no new case while Away
    assert vi("I'm back") in client.get(f"/staff/{b}/dashboard").text
    assert client.post(f"/staff/{b}/presence", data={"action": "away"}).status_code == 409
    set_now(NOW.replace(minute=5))
    assert client.post(f"/staff/{b}/presence", data={"action": "back"}).status_code == 303
    assert assign.present(db, b, NOW.replace(minute=5))
    assert client.post(f"/staff/{staff_id_of(db, 'Vũ Minh Hải')}/presence", data={"action": "away"}).status_code == 403


def staff_id_of(db, name):
    return db.execute("SELECT staff_id FROM STAFF WHERE full_name = ?", (name,)).fetchone()[0]


def test_end_shift_needs_every_note_then_hands_the_cases_over(client, db, b, yen):
    """US-5 scenario 5."""
    held = assign.open_case_ids(db, b)
    page = client.get(f"/staff/{b}/end-shift").text
    assert vi("Write a handover note for each open case before you end your shift") in page
    assert all(f'name="status_{c}"' in page for c in held)
    form = {f"{k}_{c}": f"{k} {i}" for i, c in enumerate(held) for k in ("status", "done", "next")}
    missing = dict(form)
    missing.pop(f"next_{held[0]}")
    before = db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0]
    r = client.post(f"/staff/{b}/end-shift", data=missing)
    assert r.status_code == 422 and "data-error" in r.text
    assert db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0] == before and assign.present(db, b, NOW)
    long = dict(form, **{f"done_{held[0]}": "x" * 501})
    assert client.post(f"/staff/{b}/end-shift", data=long).status_code == 422
    r = client.post(f"/staff/{b}/end-shift", data=form)
    assert r.status_code == 303 and not assign.present(db, b, NOW)
    for i, c in enumerate(held):
        last = assignments(db, c)[-1]
        assert (last["reason"], last["staff_id"], last["handover_next"]) == ("Shift end", yen, f"next {i}")
    page = client.get(f"/staff/{yen}/cases/{held[0]}").text
    assert vi("Handover note") in page and "status 0" in page and vi("What is next") in page
    assert "data-end-shift" not in client.get(f"/staff/{b}/dashboard").text                # Off until her shift ends


def test_a_shift_that_ends_without_end_shift_says_no_handover_note(client, db, user_id, b, staff_id):
    case = new_case(db, user_id("tci-000126"), NOW)
    reply(db, case, b)                                      # D-169 (R4): answered, so only her shift end moves it
    start_shift(db, staff_id("Lê Thị Hạnh"), NOW.replace(hour=19))
    set_now(NOW.replace(hour=19, minute=5))                 # within the night nurse's take limit (R15)
    page = client.get(f"/staff/{staff_id('Lê Thị Hạnh')}/cases/{case}").text
    assert assignments(db, case)[-1]["reason"] == "Shift end"
    assert "data-no-note" in page and vi("no handover note") in page


def test_end_shift_is_for_a_nurse_on_shift(client, staff_id):
    assert client.get(f"/staff/{staff_id('Vũ Minh Hải')}/end-shift").status_code == 403
    assert client.get(f"/staff/{staff_id('Lê Thị Hạnh')}/end-shift").status_code == 403    # night nurse, by day


# ---------------------------------------------------------------- BR-026: over the cap

def test_over_the_cap_shows_in_the_head_nurses_banner(client, db, user_id, b, yen):
    db.execute("UPDATE STAFF SET max_load = 2 WHERE staff_id = ?", (b,))
    db.commit()
    case = new_case(db, user_id("tci-000126"), NOW)                                        # B is the only one: over
    assert case_row(db, case)["claimed_by"] == b
    page = client.get(f"/staff/{yen}/dashboard").text
    assert f'data-over-cap="{b}"' in page and vi("over the cap") in page
    assert vi("over the cap") in client.get(f"/staff/{yen}/assign").text
    assert f'data-over-cap="{b}"' not in client.get(f"/staff/{b}/dashboard").text
