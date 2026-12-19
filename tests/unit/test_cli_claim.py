"""D-125 (proposed, lecturer review 09/12/2026): one nurse answers for one case.

spec-CLI BR-014 (take a case; only a nurse on shift acts), BR-015 (the head nurse assigns), BR-016 (urgent cases pushed by level).
A nurse is on shift by her STAFF_SHIFT rows (BR-019, D-131): at NOW (Sunday 10:00) the day nurses are, Lê Thị Hạnh (night) is not.
"""
import uuid

import pytest

from mb360.cli import actions, queue
from tests.cli_helpers import NOW, case_row
from tests.integration.helpers import vi


def staff(db, staff_id, name):
    return actions.staff_info(db, staff_id(name))


def day_shift(db, nurse):
    """Put a nurse on the day shift too (07:00 – 19:00, every day)."""
    db.execute("INSERT INTO STAFF_SHIFT VALUES (?, ?, '1234567', '07:00', '19:00')", (str(uuid.uuid4()), nurse))
    db.commit()


def off_shift(db, nurse):
    db.execute("DELETE FROM STAFF_SHIFT WHERE staff_id = ?", (nurse,))
    db.commit()


def test_taking_a_case_makes_the_nurse_its_owner(db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    actions.mark_viewed(db, boundary_case, nurse, NOW)
    row = case_row(db, boundary_case)
    assert (row["status"], row["claimed_by"], row["claimed_at"]) == ("Viewed", nurse, "2026-09-27 10:00")


def test_another_nurse_can_only_look_at_a_taken_case(db, staff_id, boundary_case):
    first, second = staff_id("Trần Thị B"), staff_id("Lê Thị Hạnh")
    day_shift(db, second)
    actions.mark_viewed(db, boundary_case, first, NOW)
    assert actions.allowed(db, boundary_case, second) == set()
    with pytest.raises(actions.ActionError) as e:
        actions.escalate(db, boundary_case, second, NOW)
    assert e.value.status == 409
    assert case_row(db, boundary_case)["status"] == "Viewed"


def test_the_first_action_on_a_free_case_takes_it(db, staff_id, boundary_case):
    nurse = staff_id("Lê Thị Hạnh")
    day_shift(db, nurse)
    actions.escalate(db, boundary_case, nurse, NOW)
    assert case_row(db, boundary_case)["claimed_by"] == nurse


def test_a_nurse_off_shift_can_only_look(db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    off_shift(db, nurse)
    assert actions.allowed(db, boundary_case, nurse) == set()
    with pytest.raises(actions.ActionError) as e:
        actions.mark_viewed(db, boundary_case, nurse, NOW)
    assert e.value.status == 403
    assert case_row(db, boundary_case)["claimed_by"] is None


def test_the_head_nurse_assigns_and_reassigns(db, staff_id, boundary_case):
    head, first, second = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B"), staff_id("Lê Thị Hạnh")
    day_shift(db, second)
    actions.assign(db, boundary_case, head, NOW, first)
    assert case_row(db, boundary_case)["claimed_by"] == first
    assert case_row(db, boundary_case)["status"] == "Not viewed"          # assigning does not change the status
    actions.assign(db, boundary_case, head, NOW, second)                  # moved to another nurse
    assert case_row(db, boundary_case)["claimed_by"] == second
    assert actions.allowed(db, boundary_case, first) == set()
    assert "view" in actions.allowed(db, boundary_case, second)           # she accepts it with "Take case"


def test_only_the_head_nurse_assigns_and_only_to_a_nurse_on_shift(db, staff_id, boundary_case):
    head, nurse = staff_id("Hoàng Thị Yến"), staff_id("Trần Thị B")
    with pytest.raises(actions.ActionError) as e:
        actions.assign(db, boundary_case, nurse, NOW, nurse)
    assert e.value.status == 403
    off_shift(db, nurse)
    with pytest.raises(actions.ActionError) as e:
        actions.assign(db, boundary_case, head, NOW, nurse)
    assert e.value.status == 422
    with pytest.raises(actions.ActionError) as e:
        actions.assign(db, boundary_case, head, NOW, staff_id("Nguyễn Văn A"))   # a doctor is not a nurse
    assert e.value.status == 422


def test_my_list_hides_the_cases_another_nurse_took(db, staff_id, boundary_case):
    first, second = staff_id("Trần Thị B"), staff_id("Lê Thị Hạnh")
    actions.mark_viewed(db, boundary_case, first, NOW)
    ids = lambda nurse, scope: [r["case_id"] for r in queue.list_cases(db, None, viewer=nurse, scope=scope)]
    assert boundary_case in ids(first, queue.MINE)
    assert boundary_case not in ids(second, queue.MINE)
    assert boundary_case in ids(second, queue.EVERYONE)


def test_levels_follow_the_priority_groups(db):
    for r in queue.list_cases(db):
        want = queue.URGENT if r["alarm"] else queue.HIGH if r["label"] in ("Above threshold", "Below threshold") else queue.ROUTINE
        assert r["level"] == want


def test_urgent_summary_lists_free_urgent_cases_until_someone_takes_them(db, staff_id):
    nurse = staff(db, staff_id, "Trần Thị B")
    summary = queue.urgent_summary(db, nurse)
    assert summary and summary["urgent"]
    assert all(r["claimed_by"] is None and r["level"] == queue.URGENT for r in summary["urgent"])
    assert summary["unowned_late"] == []                                   # only the head nurse is asked to assign
    for r in summary["urgent"] + summary["high"]:
        actions.mark_viewed(db, r["case_id"], nurse["staff_id"], NOW)
    after = queue.urgent_summary(db, nurse)
    assert after is None or not (after["urgent"] or after["high"])


def test_the_head_nurse_is_told_which_free_cases_waited_too_long(db, staff_id):
    head = staff(db, staff_id, "Hoàng Thị Yến")
    rules = {r["level"]: r["take_within_min"] for r in db.execute("SELECT * FROM RESPONSE_RULE")}
    late = queue.urgent_summary(db, head)["unowned_late"]
    assert late and all(r["claimed_by"] is None and r["waiting"] >= rules[r["level"]] for r in late)


# ---------------------------------------------------------------- pages

def test_banner_on_the_list_and_not_on_measures(client, staff_id):
    nurse = staff_id("Trần Thị B")
    page = client.get(f"/staff/{nurse}/cases").text
    assert "urgent-banner" in page and 'http-equiv="refresh"' in page
    assert "alert" not in page.lower()                                     # ALR BR-010: no "Alert" word here
    assert "urgent-banner" not in client.get(f"/staff/{nurse}/metrics").text


def test_case_page_shows_the_owner_and_view_only_reason(client, db, staff_id, boundary_case):
    first, second, head = staff_id("Trần Thị B"), staff_id("Lê Thị Hạnh"), staff_id("Hoàng Thị Yến")
    day_shift(db, second)
    assert vi("Nobody has taken this case yet") in client.get(f"/staff/{first}/cases/{boundary_case}").text
    assert client.post(f"/staff/{first}/cases/{boundary_case}/view").status_code == 303
    page = client.get(f"/staff/{second}/cases/{boundary_case}").text
    assert 'data-blocked="taken"' in page and vi("Take case") not in page
    assert vi("Taken by: {name}", name="Trần Thị B") in page
    assert "data-assign" not in page                                       # only the head nurse assigns
    page = client.get(f"/staff/{head}/cases/{boundary_case}").text
    assert "data-assign" in page
    r = client.post(f"/staff/{head}/cases/{boundary_case}/assign", data={"nurse_id": second})
    assert r.status_code == 303
    assert 'data-blocked="taken"' not in client.get(f"/staff/{second}/cases/{boundary_case}").text


def test_a_post_from_a_nurse_off_shift_is_refused(client, db, staff_id, boundary_case):
    nurse = staff_id("Trần Thị B")
    off_shift(db, nurse)
    assert client.post(f"/staff/{nurse}/cases/{boundary_case}/escalate").status_code == 403
    assert 'data-blocked="off_shift"' in client.get(f"/staff/{nurse}/cases/{boundary_case}").text


def test_sign_in_shows_the_head_nurse_and_the_shift(client):
    page = client.get("/staff").text
    assert vi("Head nurse: {name}", name="Hoàng Thị Yến") in page and vi("On shift") in page
