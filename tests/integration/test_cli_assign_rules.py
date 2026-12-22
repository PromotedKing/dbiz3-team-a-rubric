"""Pages of the case assignment rules after the flow review — spec-CLI v1.15.0 FR-044 as amended, FR-045, BR-020,
BR-024 – BR-026 notes (D-169, proposed); specs/015-cli-assign-rules/contracts/http-routes.md, research R1 – R19.

NOW = Sunday 27/09/2026 10:00: Trần Thị B and the head nurse Hoàng Thị Yến are present (B holds the Urgent seed cases
C9 / C10: 6 points of 16); Vũ Minh Hải is the doctor on duty; Nguyễn Văn A is Mai's responsible doctor. On Monday
28/09 at 07:05 no nurse has started the day shift. Limits, weights and the cap are read from the tables."""
from datetime import datetime

import pytest

from mb360.cli import assign
from tests.cli_helpers import NOW, add_nurse, assignments, case_row, new_case, presence_rows, set_now, start_shift
from tests.integration.helpers import vi

ALARM = "Severe abdominal pain"          # an alarm symptom → Urgent (BR-016)
MONDAY = datetime(2026, 9, 28, 7, 5)


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


@pytest.fixture
def b(staff_id):
    return staff_id("Trần Thị B")


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def hai(staff_id):
    return staff_id("Vũ Minh Hải")


@pytest.fixture
def van_a(staff_id):
    return staff_id("Nguyễn Văn A")


@pytest.fixture
def mai(user_id):
    return user_id("tci-000126")


# ---------------------------------------------------------------- FR-044 as amended: the first request starts the shift (R1, R19)

def test_a_page_the_roster_and_the_sign_in_start_her_shift(client, db):
    for name, how in (("Đỗ Thị Thử", "cases"), ("Cao Thị Mẫu", "roster"), ("Lý Thị Thí", "sign-in")):
        nurse = add_nurse(db, name=name)
        if how == "sign-in":
            assert client.post("/staff/sign-in", data={"staff_id": nurse}).status_code == 303
        else:
            assert client.get(f"/staff/{nurse}/{how}").status_code == 200
        assert [tuple(r) for r in presence_rows(db, nurse)] == [("On", "2026-09-27 10:00", "2026-09-27 19:00")], how


def test_the_staff_picker_starts_nobody(client, db):
    nurse = add_nurse(db)
    assert client.get("/staff").status_code == 200
    assert presence_rows(db, nurse) == []


def test_no_start_shift_button_and_the_old_action_is_refused(client, db):
    nurse = add_nurse(db)
    page = client.get(f"/staff/{nurse}/cases").text
    assert "data-start-shift" not in page and "data-start-notice" not in page
    assert "data-presence-toggle" in page and "data-end-shift" in page
    assert client.post(f"/staff/{nurse}/presence", data={"action": "start"}).status_code == 422


# ---------------------------------------------------------------- FR-045, BR-020: a doctor is given the case (R5, R6)

def test_the_doctor_given_an_urgent_case_sees_take_over_and_pass_on(client, db, hai, van_a, mai):
    set_now(MONDAY)
    case = new_case(db, mai, MONDAY, ALARM)                                   # no nurse present: the doctor on duty
    banner = client.get(f"/staff/{hai}/dashboard").text
    assert "data-given" in banner and vi("Urgent case given to you: no nurse is present") in banner
    page = client.get(f"/staff/{hai}/cases/{case}").text
    assert "data-take-over" in page and "data-pass-on" in page and vi("Pass to another doctor") in page
    r = client.post(f"/staff/{hai}/cases/{case}/pass-on")
    assert r.status_code == 303 and r.headers["location"].endswith("?done=pass_on")
    assert vi("Passed to another doctor") in client.get(r.headers["location"]).text
    last = assignments(db, case)[-1]
    assert (last["reason"], last["staff_id"], last["assigned_by"]) == ("Responsible doctor", van_a, hai)
    assert "data-pass-on" not in client.get(f"/staff/{hai}/cases/{case}").text          # no longer given to him
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    assert "data-pass-on" in page and "data-take-over" in page
    assert client.post(f"/staff/{hai}/cases/{case}/pass-on").status_code == 403


def test_the_case_history_lists_the_doctor_steps_and_any_doctor_takes_it_over(client, db, van_a, mai):
    case = new_case(db, mai, MONDAY, ALARM)
    set_now(MONDAY.replace(minute=20))                                        # nobody took it over: every doctor
    page = client.get(f"/staff/{van_a}/cases/{case}").text
    for reason in ("Doctor on duty", "Responsible doctor"):
        assert f'data-reason="{reason}"' in page and vi(reason) in page
    assert "data-all-doctors" in page and vi("All doctors") in page
    assert "data-take-over" in page and "data-pass-on" not in page
    assert client.post(f"/staff/{van_a}/cases/{case}/take-over").status_code == 303
    row = case_row(db, case)
    assert (row["status"], row["assigned_doctor_id"]) == ("Escalated to doctor", van_a)


# ---------------------------------------------------------------- BR-024: the head nurse's window (R16)

def test_the_head_nurse_sees_how_long_before_the_system_reassigns(client, db, yen, mai):
    case = new_case(db, mai, NOW.replace(hour=9, minute=30))                  # Routine: back to her at 10:00 (b)
    page = client.get(f"/staff/{yen}/cases/{case}").text
    assert case_row(db, case)["claimed_by"] == yen
    take = db.execute("SELECT take_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()[0]
    assert f'data-reassign-in="{take}"' in page
    assert vi("{t} left before the system reassigns it", t=vi("{m} min", m=take)) in page


# ---------------------------------------------------------------- BR-025: End shift when nobody can take over (R11)

def test_end_shift_refused_is_shown_on_the_page(client, db, b):
    db.execute("DELETE FROM STAFF_SHIFT WHERE staff_id <> ?", (b,))
    db.commit()
    form = {f"{k}_{c}": "x" for c in assign.open_case_ids(db, b) for k in ("status", "done", "next")}
    before = db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0]
    r = client.post(f"/staff/{b}/end-shift", data=form)
    assert r.status_code == 409 and vi("Nobody can take over your cases now. Tell the head nurse.") in r.text
    assert assign.present(db, b, NOW) and db.execute("SELECT COUNT(*) FROM CASE_ASSIGNMENT").fetchone()[0] == before


# ---------------------------------------------------------------- BR-026, FR-036, FR-043: points and lateness (R9, R10)

def test_the_assign_page_and_the_roster_count_points(client, db, b, yen):
    assert vi("{n}/{max} points", n=6, max=16) in client.get(f"/staff/{yen}/assign").text
    late = add_nurse(db)
    start_shift(db, late, NOW.replace(hour=7, minute=25))
    page = client.get(f"/staff/{b}/roster").text
    assert vi("Started {t} late", t=vi("{m} min", m=25)) in page and vi("{n}/{max} points", n=6, max=16) in page


def test_over_the_cap_in_points_in_the_head_nurses_banner(client, db, b, yen):
    db.execute("UPDATE STAFF SET max_load = 5 WHERE staff_id = ?", (b,))
    db.commit()
    page = client.get(f"/staff/{yen}/cases").text
    assert f'data-over-cap="{b}"' in page and vi("{n}/{max} points", n=6, max=5) in page
