"""27/12/2026 (Hải Anh, D-209 proposed): on the served demo an Urgent report reaches a nurse first, even right after a restart
when nobody has opened the clinical web; and a nurse who arrives in the same minute gets the case back from the doctor."""
from datetime import timedelta

from mb360 import clock, persona
from mb360.cli import assign
from tests.acc_helpers import tci_home
from tests.integration.test_server_restart import start  # noqa: F401 (fixture)

URGENT = {"metric": "Symptom", "symptoms": ["Fits or fainting"]}


def report(server, client):
    """Mai sends an Urgent report; her newest case."""
    tci_home(client)
    client.get(f"/m/{persona.USER}/home")                    # the session is opened again from the TCI app (D-100)
    r = client.post(f"/m/{persona.USER}/report", data=URGENT | {"measured_at": (clock.now() - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M")})
    assert r.status_code == 303 and "/reports/" in r.headers["location"]
    return case(server, server.conn.execute("SELECT case_id FROM CARE_CASE ORDER BY created_at DESC, rowid DESC LIMIT 1").fetchone()[0])


def case(server, case_id):
    return server.conn.execute("SELECT * FROM CARE_CASE WHERE case_id = ?", (case_id,)).fetchone()


def test_an_urgent_report_goes_to_the_demo_nurse_before_anybody_opened_the_staff_web(start):
    server, client = start()
    assert report(server, client)["claimed_by"] == persona.NURSE
    assert client.post("/showcase/reset").status_code == 303
    assert report(server, client)["claimed_by"] == persona.NURSE


def test_a_nurse_who_arrives_in_the_same_minute_gets_the_case_from_the_doctor(start, monkeypatch):
    server, client = start()
    now = clock.now()
    monkeypatch.setattr(clock, "now", lambda: now)
    server.conn.execute("DELETE FROM STAFF_PRESENCE")          # nobody has started a shift
    server.conn.commit()
    c = report(server, client)
    doctor = assign.latest(server.conn, c["case_id"])
    assert doctor["reason"] == assign.DOCTOR_ON_DUTY and doctor["staff_id"] == persona.DOCTOR
    assert client.get(f"/staff/{persona.NURSE}/dashboard").status_code == 200
    last = assign.latest(server.conn, c["case_id"])
    assert last["reason"] == assign.NEW_CASE and last["staff_id"] == case(server, c["case_id"])["claimed_by"] == persona.NURSE
