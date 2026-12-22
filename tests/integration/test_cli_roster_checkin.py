"""Roster page and start of shift through the pages — spec-CLI v1.14.0 US-6, US-7, FR-043, FR-044, BR-025 as amended,
BR-027 (D-168, proposed); specs/014-cli-roster-checkin/contracts/http-routes.md. R9 confirmed by the user on 20/12/2026:
the absent nurse's banner line goes to the head nurse present only.

NOW = Sunday 27/09/2026 10:00: Trần Thị B, the head nurse Hoàng Thị Yến and the boundary nurse S06 started the day
shift at 07:00 (S06 is Away); Lê Thị Hạnh works nights; Vũ Minh Hải is the doctor on duty. The test nurse of
`add_nurse` works the day shift and has not started it (180 minutes late at NOW; grace 10 from STAFF_SHIFT).

D-169 (proposed; specs/015-cli-assign-rules, research R1, R19, R20): no "Start shift" button — her first page or action
starts her shift. The tests of the button are rewritten to that rule."""
import pytest

from mb360.cli import assign
from tests.cli_helpers import NOW, RPT010, add_nurse, assignments, case_by_code, new_case, presence_rows, set_now
from tests.integration.helpers import vi

S06 = "fadedc75-d27b-5ef7-b51f-d633f8dca42d"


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
def doctor(staff_id):
    return staff_id("Vũ Minh Hải")


def start(client, staff):
    return client.post(f"/staff/{staff}/presence", data={"action": "start", "back": f"/staff/{staff}/cases"})


# ---------------------------------------------------------------- US-7: the start of shift (FR-044 as amended by D-169)

def test_her_first_page_starts_her_shift(client, db):
    nurse = add_nurse(db)
    assert presence_rows(db, nurse) == []
    page = client.get(f"/staff/{nurse}/cases").text
    assert [tuple(x) for x in presence_rows(db, nurse)] == [("On", "2026-09-27 10:00", "2026-09-27 19:00")]
    assert "data-start-shift" not in page and "data-start-notice" not in page                 # R19: no button, no notice
    assert vi("Step away") in page and "data-end-shift" in page
    assert vi("On shift until {time}", time="19:00") in page
    client.get(f"/staff/{nurse}/dashboard")
    assert len(presence_rows(db, nurse)) == 1                                                  # once


def test_the_start_shift_action_is_gone(client, db):
    nurse = add_nurse(db)
    assert start(client, nurse).status_code == 422
    assert [x["status"] for x in presence_rows(db, nurse)] == ["On"]                           # the request started it


def test_a_doctor_or_a_nurse_off_shift_is_never_checked_in(client, db, doctor, staff_id):
    client.get(f"/staff/{doctor}/cases")
    client.get(f"/staff/{staff_id('Lê Thị Hạnh')}/cases")                                    # her shift begins at 19:00
    client.get("/staff")                                                                      # the picker starts nobody
    assert db.execute("SELECT COUNT(*) FROM STAFF_PRESENCE").fetchone()[0] == 8


def test_the_seed_nurses_have_started(client, b, yen):
    for nurse in (b, yen):
        assert "data-start-shift" not in client.get(f"/staff/{nurse}/cases").text


def test_a_nurse_who_had_not_started_acts_at_once(client, db, user_id):
    """D-169 (R1, A1): never refused for a missing start; her first request starts it."""
    nurse = add_nurse(db)
    assert client.get(f"/staff/{nurse}/end-shift").status_code == 200
    other = add_nurse(db, name="Cao Thị Mẫu")
    assert client.post(f"/staff/{other}/presence", data={"action": "away"}).status_code == 303
    assert sorted(x["status"] for x in presence_rows(db, other)) == ["Away", "On"]


# ---------------------------------------------------------------- US-7: an absent nurse (BR-027, R9)

def test_the_head_nurse_sees_who_has_not_started(client, db, yen, b, doctor):
    nurse = add_nurse(db)
    line = vi("{name} has not started the shift ({n} min late)", name="Đỗ Thị Thử", n=180)
    page = client.get(f"/staff/{yen}/cases").text
    assert line in page and f'data-absent="{nurse}"' in page
    assert line not in client.get(f"/staff/{b}/cases").text                       # only the head nurse (R9)
    assert line not in client.get(f"/staff/{doctor}/cases").text                  # not the doctor on duty (R9)
    client.get(f"/staff/{nurse}/cases")                                           # D-169: her first page starts it
    assert line not in client.get(f"/staff/{yen}/cases").text


def test_the_assignment_history_shows_absent(client, db, user_id, yen, b):
    nurse = add_nurse(db)
    early = NOW.replace(hour=7, minute=5)
    set_now(early)
    case = new_case(db, user_id("tci-000126"), early)
    assign.record(db, case, nurse, early, assign.NEW_CASE, acknowledged=early)    # as data written before D-168
    db.commit()
    set_now(NOW.replace(hour=7, minute=10))             # D-169: read when the grace (10) passed, before B's own limits
    page = client.get(f"/staff/{yen}/cases/{case}").text                          # the read works the move out
    assert 'data-reason="Absent"' in page and vi("Absent") in page
    assert [(r["reason"], r["staff_id"]) for r in assignments(db, case)][-1] == ("Absent", b)


# ---------------------------------------------------------------- US-6: the roster page (FR-043, R11, R12)

def written(db):
    return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in
            ("STAFF_PRESENCE", "CASE_ASSIGNMENT", "CARE_CASE", "CASE_STATUS_HISTORY", "STAFF_RESPONSE", "NOTIFICATION")}


def test_every_staff_member_sees_the_roster(client, b, yen, staff_id):
    for who in (b, yen, staff_id("Nguyễn Văn A")):
        r = client.get(f"/staff/{who}/roster")
        assert r.status_code == 200
        page = r.text
        assert vi("Roster") in page and vi("Week {from} – {to}", **{"from": "21/09/2026", "to": "27/09/2026"}) in page
        assert "07:00 – 19:00" in page and "19:00 – 07:00" in page
        assert vi("Today") in page and vi("since {time}", time="07:00") in page      # D-182: who works now, in today's cells
        assert vi("Doctor on duty") in page and vi("Dr. {name}", name="Vũ Minh Hải") in page


def test_working_now_on_the_page(client, db, b):
    add_nurse(db)
    page = client.get(f"/staff/{b}/roster").text
    assert vi("{n}/{max} points", n=6, max=16) in page                         # D-169: B holds C9 and C10, Urgent 3 each
    assert vi("Started on time") in page and vi("Away since {time}", time="07:00") in page
    assert vi("Not started, {n} min late", n=180) in page
    assert vi("Head nurse") in page


def test_the_roster_shows_no_mother_and_writes_nothing(client, db, b):
    add_nurse(db)                                                              # absent: a case read would move
    before = written(db)
    for _ in range(2):
        page = client.get(f"/staff/{b}/roster").text
    assert written(db) == before
    content = page.split("<main>")[1]                    # the banner of BR-016 stays on every page but Measures (FR-031)
    for (name,) in db.execute("SELECT full_name FROM USER_ACCOUNT"):
        assert name not in content


def test_an_unknown_staff_member_gets_no_roster(client):
    assert client.get("/staff/00000000-0000-0000-0000-000000000000/roster").status_code == 404


def test_every_clinical_page_links_to_the_roster(client, b, staff_id):
    for who, where in ((b, "cases"), (staff_id("Vũ Minh Hải"), "dashboard")):         # D-184: the doctor's link is on "My work"
        page = client.get(f"/staff/{who}/{where}").text
        assert f'href="/staff/{who}/roster"' in page and vi("Roster") in page
    assert 'aria-current="page"' in client.get(f"/staff/{b}/roster").text.split(f'href="/staff/{b}/roster"')[1][:40]
