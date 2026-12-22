"""Pages of a case a doctor does not answer in time — spec-CLI v1.16.0 BR-028, FR-046 (D-142, proposed);
specs/016-cli-doctor-overdue/contracts/http-routes.md, research R8.

NOW = Sunday 27/09/2026 10:00: a Routine case of Lan, created 09:45 and escalated at 09:50 to Nguyễn Văn A (her
responsible doctor, also the backup doctor on duty); with no answer by 10:20 it goes to the head nurse Hoàng Thị Yến."""
from datetime import timedelta

import pytest

from mb360.cli import actions
from tests.cli_helpers import NOW, assignments, case_row, new_case, set_now
from tests.integration.helpers import vi

LATE = NOW.replace(hour=10, minute=22)


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")      # never call the network from tests


@pytest.fixture
def yen(staff_id):
    return staff_id("Hoàng Thị Yến")


@pytest.fixture
def hai(staff_id):
    return staff_id("Vũ Minh Hải")


@pytest.fixture
def escalated(db, user_id):
    case = new_case(db, user_id("tci-000123"), NOW.replace(hour=9, minute=45))
    actions.escalate(db, case, case_row(db, case)["claimed_by"], NOW.replace(hour=9, minute=50))
    return case


def test_the_head_nurse_sees_the_case_and_gives_it_to_another_doctor(client, db, escalated, yen, hai):
    set_now(LATE)
    banner = client.get(f"/staff/{yen}/cases").text
    assert f'data-doctor-late="{escalated}"' in banner
    assert vi("A doctor did not answer this case in time: give it to another doctor") in banner
    take = db.execute("SELECT take_within_min FROM RESPONSE_RULE WHERE level = 'Routine'").fetchone()[0]
    page = client.get(f"/staff/{yen}/cases/{escalated}").text
    assert "data-give-doctor" in page and vi("Give to another doctor") in page
    assert f'data-give-in="{take - 2}"' in page
    assert 'data-reason="Doctor overdue"' in page and vi("Doctor did not answer in time") in page
    r = client.post(f"/staff/{yen}/cases/{escalated}/give-doctor")
    assert r.status_code == 303 and r.headers["location"].endswith("?done=give_doctor")
    page = client.get(r.headers["location"]).text
    assert vi("Given to another doctor") in page and "data-give-doctor" not in page
    row = assignments(db, escalated)[-1]
    assert (row["reason"], row["staff_id"], row["assigned_by"]) == ("Doctor on duty", hai, yen)
    assert f'data-doctor-late="{escalated}"' not in client.get(f"/staff/{yen}/cases").text


def test_another_nurse_is_refused_and_sees_no_button(client, db, escalated, staff_id):
    set_now(LATE)
    b = staff_id("Trần Thị B")
    assert "data-give-doctor" not in client.get(f"/staff/{b}/cases/{escalated}").text
    assert client.post(f"/staff/{b}/cases/{escalated}/give-doctor").status_code == 403


def test_the_history_names_the_backup_doctor(client, db, escalated, yen):
    set_now(NOW.replace(hour=11, minute=10))         # 10:30 → Hải; silent till 11:00 → the head nurse; 11:10 → backup
    page = client.get(f"/staff/{yen}/cases/{escalated}").text
    assert 'data-reason="Backup doctor"' in page and vi("Backup doctor on duty") in page


def test_the_roster_page_names_the_backup_doctor(client, yen):
    page = client.get(f"/staff/{yen}/roster").text
    assert "data-backup-doctor" in page and vi("Backup doctor on duty") in page and "Nguyễn Văn A" in page
