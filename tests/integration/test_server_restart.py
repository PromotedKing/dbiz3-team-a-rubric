"""D-100 (proposed), 16/11/2026, reported by Sang: after every expired session the hosted app sent the mother through consent
and setup again. Cause: on the free hosting plan the database file is lost at each restart (sleep after ~15 minutes idle,
every deploy), so her consent, profile and session were gone. These tests run mb360.server itself on a temporary file."""
import importlib
import sys

import pytest
from fastapi.testclient import TestClient
from markupsafe import escape

from mb360 import clock, persona, tci_feed, ui
from mb360.acc import entry
from mb360.bot import llm


@pytest.fixture
def start(tmp_path, monkeypatch):
    """start() imports mb360.server as the platform starts it; start(wipe=True) first deletes the database file (a restart)."""
    db_file = tmp_path / "mb360-app.sqlite"
    monkeypatch.setenv("MB360_DB", str(db_file))
    monkeypatch.delenv("RENDER", raising=False)
    monkeypatch.setattr(persona, "_copy_art", lambda: None)
    for module, name in ((ui, "SHOWCASE"), (ui, "DATA_SINCE"), (entry, "SECURE_COOKIE"), (llm, "_fallback")):
        monkeypatch.setattr(module, name, getattr(module, name))      # restored after the test
    opened = []

    def run(wipe=False):
        if wipe and db_file.exists():
            for conn in opened:
                conn.close()
            db_file.unlink()
        sys.modules.pop("mb360.server", None)
        ui.DATA_SINCE = None                                          # a new process starts without it
        server = importlib.import_module("mb360.server")
        opened.append(server.conn)
        return server, TestClient(server.app, follow_redirects=False)
    yield run
    for conn in opened:
        conn.close()
    sys.modules.pop("mb360.server", None)
    clock.reset()


def open_from_tci(client, server):
    me = server.conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (persona.USER,)).fetchone()
    return client.post("/tci/open", data={k: me[k] for k in ("tci_account_ref", "full_name", "phone", "date_of_birth", "record_code")} | {"sex": "Female"})


def test_a_new_database_starts_after_the_first_opening(start):
    """The sample mother has agreed and set up her pregnancy: opening from the TCI app goes straight to Home."""
    server, client = start()
    r = open_from_tci(client, server)
    assert r.status_code == 303 and r.headers["location"] == f"/m/{persona.USER}/home"
    assert client.get(r.headers["location"]).status_code == 200


def test_restart_keeps_her_out_of_consent_and_setup(start):
    server, client = start()
    open_from_tci(client, server)
    server, client2 = start(wipe=True)                                   # the platform restarted: the file is gone
    client2.cookies.update(client.cookies)                                # the phone still has its old session cookie
    r = client2.get(f"/m/{persona.USER}/home")
    assert r.status_code == 303 and r.headers["location"] == f"/m/{persona.USER}/home"   # reopened, not S-043
    assert entry.valid_session(server.conn, r.cookies.get(entry.COOKIE), persona.USER, clock.now())
    assert client2.get(f"/m/{persona.USER}/home").status_code == 200


def test_a_post_with_a_lost_session_goes_back_to_its_page(start):
    server, client = start()
    page = f"http://testserver/m/{persona.USER}/chat"
    r = client.post(f"/m/{persona.USER}/chat", data={"text": "Bà bầu nên ăn gì?"}, headers={"referer": page})
    assert r.status_code == 303 and r.headers["location"] == f"/m/{persona.USER}/chat"
    assert server.conn.execute("SELECT COUNT(*) FROM CHAT_MESSAGE WHERE text = 'Bà bầu nên ăn gì?'").fetchone()[0] == 0   # not replayed


def test_another_mothers_page_still_needs_her_own_session(start):
    server, client = start()
    other = server.conn.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref = 'tci-000123'").fetchone()[0]
    r = client.get(f"/m/{other}/home")
    assert r.status_code == 303 and r.headers["location"] == "/session-expired"


def test_the_reset_button_still_shows_the_first_opening(start):
    server, client = start()
    assert client.post("/showcase/reset").status_code == 303
    r = open_from_tci(client, server)
    assert r.status_code == 200 and "/tci/consent" in r.text                # S-001 state 2: consent again, on purpose


@pytest.mark.parametrize("ref", ["tci-000133", "tci-000123"])
def test_the_reset_button_shows_the_first_opening_of_every_listed_mother(start, ref):
    """D-147: An Nhiên and Lan too, from consent to Home, with the hospital's due date and their own data kept."""
    server, client = start()
    client.post("/showcase/reset")
    me = dict(server.conn.execute("SELECT * FROM USER_ACCOUNT WHERE tci_account_ref=?", (ref,)).fetchone())
    uid, visits = me["user_id"], server.conn.execute("SELECT COUNT(*) FROM VISIT WHERE user_id=?", (me["user_id"],)).fetchone()[0]
    ident = {k: v for k, v in me.items() if v is not None}
    assert "/tci/consent" in client.post("/tci/open", data=ident).text
    assert client.post("/tci/consent", data=ident | {"action": "agree", "agree": "on"}).headers["location"] == f"/m/{uid}/guide"
    assert client.get(f"/m/{uid}/guide/done").headers["location"] == f"/m/{uid}/setup"
    edd = tci_feed.hospital_edd(server.conn, uid)
    assert f'value="{edd}"' in client.get(f"/m/{uid}/setup").text
    done = client.post(f"/m/{uid}/setup", data={"date_type": "EDD", "date": edd})
    assert done.status_code == 303 and done.headers["location"].startswith(f"/m/{uid}/home")
    assert client.get(f"/m/{uid}/home").status_code == 200
    assert client.post("/tci/open", data=ident).headers["location"] == f"/m/{uid}/home"      # only the first opening
    assert server.conn.execute("SELECT COUNT(*) FROM VISIT WHERE user_id=?", (uid,)).fetchone()[0] == visits


def _demo_counts(conn):
    tables = ("VISIT", "DIARY_ENTRY", "HEALTH_METRIC_RECORD", "TCI_HOST_APPOINTMENT", "NOTIFICATION")
    return {
        row["tci_account_ref"]: tuple(
            conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=?", (row["user_id"],)).fetchone()[0]
            for table in tables
        )
        for row in conn.execute("SELECT user_id,tci_account_ref FROM USER_ACCOUNT")
    }


def test_reset_restores_all_shown_mothers_and_foreign_keys(start, monkeypatch):
    from datetime import datetime

    now = datetime(2026, 11, 18, 10)
    monkeypatch.setattr(clock, "now", lambda: now)
    server, client = start()
    before = _demo_counts(server.conn)
    # D-181 (proposed): the served demo has no report above the threshold (Mai 146/94, D-190; Lan 150/95)
    assert tuple(map(sum, zip(*before.values()))) == (11, 146, 63, 13, 5)      # without the two hidden mothers (D-204)
    for _ in range(2):
        assert client.post("/showcase/reset").status_code == 303
        assert _demo_counts(server.conn) == before
        assert server.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not server.conn.execute("PRAGMA foreign_key_check").fetchall()
        anh = server.conn.execute("SELECT user_id FROM USER_ACCOUNT WHERE tci_account_ref='tci-000133'").fetchone()[0]
        assert server.conn.execute("SELECT COUNT(*) FROM NOTIFICATION WHERE user_id=? AND read_at IS NULL", (anh,)).fetchone()[0] == 0   # D-145: a new mother, no case and no visit
        assert not entry.has_consent(server.conn, persona.USER)
        assert server.conn.execute("SELECT 1 FROM PREGNANCY_PROFILE WHERE user_id=?", (persona.USER,)).fetchone() is None
    assert open_from_tci(client, server).status_code == 200
    me = dict(server.conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id=?", (persona.USER,)).fetchone())
    response = client.post("/tci/consent", data={k: v for k, v in me.items() if v is not None} | {"action": "agree", "agree": "on"})
    assert response.headers["location"] == f"/m/{persona.USER}/guide"
    assert client.get(f"/m/{persona.USER}/guide/done").headers["location"] == f"/m/{persona.USER}/setup"


def test_reset_removes_interactive_booking_and_reinstalls_demo(start, monkeypatch):
    from datetime import datetime
    import html
    import re

    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 11, 18, 10))
    server, client = start()
    before = _demo_counts(server.conn)
    doctor = server.conn.execute("SELECT staff_id FROM STAFF WHERE full_name='Nguyễn Văn A'").fetchone()[0]
    preview = client.post("/tci/booking", data={
        "day": "2026-11-20", "time": "10:00", "doctor": doctor, "mode": "doctor",
        "facility": "Bệnh viện Thu Cúc", "specialty": "Sản khoa", "reason": "Reset regression",
    })
    assert preview.status_code == 200
    form = {key: html.unescape(value) for key, value in re.findall(
        r'name="(payload|signature)" value="([^"]+)"', preview.text
    )}
    assert client.post("/tci/booking/confirm", data=form).status_code == 303
    assert server.conn.execute("SELECT COUNT(*) FROM TCI_HOST_APPOINTMENT").fetchone()[0] == 26
    assert client.post("/showcase/reset").status_code == 303
    assert _demo_counts(server.conn) == before
    assert server.conn.execute("SELECT COUNT(*) FROM TCI_HOST_APPOINTMENT WHERE reason='Reset regression'").fetchone()[0] == 0


def test_reset_restores_foreign_keys_when_deletion_fails(start):
    server, client = start()
    server.conn.execute("""CREATE TRIGGER reject_demo_reset BEFORE DELETE ON USER_ACCOUNT
                           BEGIN SELECT RAISE(ABORT, 'reset test failure'); END""")
    server.conn.commit()
    before = _demo_counts(server.conn)
    with pytest.raises(Exception, match="reset test failure"):
        client.post("/showcase/reset")
    assert server.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert not server.conn.in_transaction
    assert _demo_counts(server.conn) == before
    assert not server.conn.execute("PRAGMA foreign_key_check").fetchall()


def test_demo_panel_can_be_hidden(start):
    """29/11/2026: the demo panel beside the app has "Ẩn bảng này", and "Hiện bảng demo" brings it back (kept in the browser)."""
    server, client = start()
    page = client.get("/tci").text
    assert 'data-panel-toggle="off"' in page and 'data-panel-toggle="on"' in page and "mb360-panel" in page
    assert ui.t("Hide this panel") in page and ui.t("Show the demo panel") in page


def test_testers_see_when_the_demo_data_was_reset(start):
    """QA BUG-28 (D-124, proposed): a fresh database says from when the demo data dates; a kept file says nothing."""
    server, client = start()
    assert ui.DATA_SINCE is not None
    when = ui.show_time(ui.DATA_SINCE)
    label = ui.t("Demo data was reset at {time} when the server started; reports sent before that are gone.", time=when)
    assert "data-data-since" in client.get("/tci").text and str(escape(label)) in client.get("/tci").text
    server, client = start()                                          # restart with the file kept (a paid disk)
    assert ui.DATA_SINCE is None and "data-data-since" not in client.get("/tci").text


def test_a_file_built_before_a_column_was_added_is_built_again(start, tmp_path):
    """D-168 (proposed), research R15: STAFF_SHIFT gained `checkin_grace_min` with no new table; a file kept from before
    must not be reused (the first "Start shift" would fail on it), so it is set aside and the server starts afresh."""
    import sqlite3

    from mb360 import db as dbmod
    old = tmp_path / "mb360-app.sqlite"
    conn = dbmod.build(str(old))
    conn.execute("ALTER TABLE STAFF_SHIFT DROP COLUMN checkin_grace_min")
    conn.commit()
    conn.close()
    server, _ = start()
    assert (tmp_path / "mb360-app.sqlite.old").exists()
    columns = {r[1] for r in server.conn.execute("PRAGMA table_info(STAFF_SHIFT)")}
    assert "checkin_grace_min" in columns
    kept = sqlite3.connect(str(tmp_path / "mb360-app.sqlite.old"))
    assert "checkin_grace_min" not in {r[1] for r in kept.execute("PRAGMA table_info(STAFF_SHIFT)")}
    kept.close()


def test_a_file_with_the_current_schema_is_kept(start, tmp_path):
    start()
    start()                                                                # a restart without a schema change
    assert not (tmp_path / "mb360-app.sqlite.old").exists()


def test_the_demo_nurse_starts_her_shift_on_the_live_demo(start):
    """D-168 (proposed), research R13: no code starts a shift for anybody at start-up. D-169 (proposed, R1): on the live
    demo the demo nurse's first page starts it. Her shifts never end within a week, so her start has no end and she is
    never absent (BR-027)."""
    from mb360.cli import assign
    server, client = start()
    nurse = persona.NURSE
    count = "SELECT COUNT(*) FROM STAFF_PRESENCE WHERE staff_id = ?"
    assert server.conn.execute(count, (nurse,)).fetchone()[0] == 0
    assert nurse not in {n["staff_id"] for n in assign.absent_nurses(server.conn, clock.now())}
    assert "data-start-shift" not in client.get(f"/staff/{nurse}/cases").text
    assert tuple(server.conn.execute("SELECT status, until FROM STAFF_PRESENCE WHERE staff_id = ?", (nurse,)).fetchone()) == ("On", None)
    assert assign.present(server.conn, nurse, clock.now())
    client.get(f"/staff/{nurse}/dashboard")
    assert server.conn.execute(count, (nurse,)).fetchone()[0] == 1


def test_the_demo_moves_the_assignments_with_their_cases(start):
    """Review 22/12/2026 (D-179): the dates of the sample cases follow today; who held them, and since when, must follow too."""
    server, _ = start()
    early = server.conn.execute("""SELECT COUNT(*) FROM CARE_CASE c LEFT JOIN CASE_ASSIGNMENT a USING(case_id)
                                   WHERE a.assigned_at < c.created_at OR c.claimed_at < c.created_at""").fetchone()[0]
    assert early == 0


def test_a_chat_question_reopens_an_expired_session_under_the_lock(start, monkeypatch):
    """A chat POST is outside the lock of the other requests (serial.py), but reopening the session writes and commits."""
    server, client = start()
    open_from_tci(client, server)
    client.cookies.delete(entry.COOKIE)
    held, reopen = [], entry.reopen
    monkeypatch.setattr(entry, "reopen", lambda *a: (held.append(server.serial.LOCK.locked()), reopen(*a))[1])
    assert client.post(f"/m/{persona.USER}/chat", data={"text": "Bà bầu ăn gì?"}).status_code == 303
    assert held == [True]


def test_the_hidden_mothers_are_on_no_staff_page(start):
    """D-204 (proposed): also when the data file was built before they were hidden, and after a reset."""
    server, client = start()
    conn = server.conn
    staff = [r[0] for r in conn.execute("SELECT staff_id FROM STAFF")]

    def check():
        assert conn.execute("SELECT 1 FROM USER_ACCOUNT WHERE tci_account_ref IN ('tci-000126', 'tci-000128')").fetchone() is None
        assert conn.execute("SELECT COUNT(*) FROM CARE_CASE").fetchone()[0] > 0                 # the others keep their cases
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == [] and conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        for sid in staff:
            for page in ("dashboard", "cases", "cases?filter=All", "notifications", "mothers", "assign", "metrics"):
                text = client.get(f"/staff/{sid}/{page}", follow_redirects=True).text
                assert "Phạm Ngọc Mai" not in text and "Đỗ Thị Hương" not in text
    check()
    client.post("/showcase/reset")
    check()
    conn.execute("""INSERT INTO USER_ACCOUNT SELECT 'a7354260-026f-5459-bc86-fdb7192e9b9c', 'tci-000126', 'Phạm Ngọc Mai', '0900000104', date_of_birth, sex, 'TC-00126', role
                    FROM USER_ACCOUNT WHERE user_id = ?""", (persona.USER,))
    conn.commit()
    server, client = start()
    conn = server.conn
    check()
