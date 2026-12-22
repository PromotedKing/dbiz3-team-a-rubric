"""Audit of 22/12/2026 (D-172 – D-174, proposed): the parts that need no page."""
import asyncio
import sqlite3
from datetime import datetime, timedelta

import pytest

from mb360 import audit, bodyfirst, gate, keepalive
from mb360 import db as dbmod
from mb360.bot import classify, pace


@pytest.mark.parametrize("text", [
    "thai máy yếu", "hôm nay thai máy yếu hẳn", "nước ối rỉ ra", "ối rỉ", "nuoc oi ri ra", "em bị rò ối", "ối ra nhiều quá",
    "bụng đau quặn từng cơn", "con không máy từ sáng", "bé ít máy hơn mọi hôm", "the baby is moving less"])
def test_danger_signs_in_other_words(text):
    assert classify.classify(text) == {"category": "needs_nurse", "danger": True}


@pytest.mark.parametrize("text", [
    "nước ối là gì", "nước ối ra sao là bình thường", "thai máy từ tuần thứ mấy", "em không bị rò ối", "nếu bà bầu rỉ ối thì cần làm gì"])
def test_questions_about_waters_and_movements_stay_general(text):
    assert classify.classify(text) == {"category": "general", "danger": False}


# ---------------------------------------------------------------- a form is received before the lock

def call(chunks, path="/m/u1/reports", headers=(), hang=False):
    """Sends the body in `chunks`; returns (status, the body the app got or None)."""
    messages = [{"type": "http.request", "body": c, "more_body": i < len(chunks) - 1 or hang} for i, c in enumerate(chunks)]
    got, sent = [], []

    async def receive():
        if messages:
            return messages.pop(0)
        await asyncio.sleep(3600)

    async def app(scope, receive, send):
        body, more = b"", True
        while more:
            m = await receive()
            body, more = body + m["body"], m["more_body"]
        got.append(body)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    async def send(m):
        sent.append(m)

    scope = {"type": "http", "method": "POST", "path": path, "headers": list(headers)}
    asyncio.run(bodyfirst.BodyFirst(app)(scope, receive, send))
    return next(m["status"] for m in sent if m["type"] == "http.response.start"), got[0] if got else None


def test_the_app_gets_the_whole_body():
    assert call([b"a=1&", b"b=2"]) == (200, b"a=1&b=2")
    assert call([b""]) == (200, b"")
    photos = [b"x" * bodyfirst.MB] * 3 + [b"end"]                     # goes through the temporary file
    assert call(photos, path="/m/u1/diary") == (200, b"".join(photos))


def test_a_body_that_is_too_large_never_reaches_the_app():
    assert call([b"x" * bodyfirst.MB, b"x"]) == (413, None)                                       # no length declared
    assert call([b"x" * bodyfirst.MB] * 52, path="/m/u1/diary") == (413, None)
    assert call([b""], headers=[(b"content-length", str(bodyfirst.DRAIN_MAX + 1).encode())]) == (413, None)      # not read at all


def test_a_body_that_stops_arriving_is_refused(monkeypatch):
    monkeypatch.setattr(bodyfirst, "IDLE_S", 0.05)
    assert call([b"a=1"], hang=True) == (408, None)


# ---------------------------------------------------------------- pace of the LLM questions

def test_pace_per_mother_everyone_and_day():
    at = [0.0]
    p = pace.Pace(now=lambda: at[0])
    assert [p.allow("a") for _ in range(pace.PER_MOTHER + 1)] == [True] * pace.PER_MOTHER + [False]
    assert p.allow("b")                                               # another mother is not held back
    others = [p.allow(f"m{i}") for i in range(pace.EVERYONE)]
    assert others.count(True) == pace.EVERYONE - pace.PER_MOTHER - 1
    at[0] = pace.MINUTE
    assert p.allow("a")
    while len(p._asked) < pace.PER_DAY:
        at[0] += pace.MINUTE
        p.allow("a")
    at[0] += pace.MINUTE
    assert not p.allow("a")
    at[0] += pace.DAY
    assert p.allow("a")


# ---------------------------------------------------------------- a schema change keeps the testers' data

def test_rows_move_to_the_new_schema(tmp_path):
    old = dbmod.build()
    audit.install(old)
    rows = [tuple(r) for r in old.execute("SELECT staff_id, weekdays FROM STAFF_SHIFT ORDER BY shift_id")]
    grace = [r[0] for r in old.execute("SELECT checkin_grace_min FROM STAFF_SHIFT ORDER BY shift_id")]
    old.execute("UPDATE USER_ACCOUNT SET full_name = 'Written by a tester' WHERE tci_account_ref = 'tci-000123'")
    old.executescript("""PRAGMA foreign_keys = OFF; DROP TABLE RESPONSE_RULE;
        CREATE TABLE T2 AS SELECT shift_id, staff_id, weekdays, start_time, end_time FROM STAFF_SHIFT;
        DROP TABLE STAFF_SHIFT; ALTER TABLE T2 RENAME TO STAFF_SHIFT;""")
    assert not dbmod.matches_schema(old)
    path = str(tmp_path / "new.sqlite")
    assert dbmod.carry_over(old, path)
    new = dbmod.open_file(path)
    assert dbmod.matches_schema(new)
    assert new.execute("SELECT full_name FROM USER_ACCOUNT WHERE tci_account_ref = 'tci-000123'").fetchone()[0] == "Written by a tester"
    assert [tuple(r) for r in new.execute("SELECT staff_id, weekdays FROM STAFF_SHIFT ORDER BY shift_id")] == rows
    assert [r[0] for r in new.execute("SELECT checkin_grace_min FROM STAFF_SHIFT ORDER BY shift_id")] == grace   # from the seed row
    assert new.execute("SELECT COUNT(*) FROM RESPONSE_RULE").fetchone()[0] > 0                                   # a new table: its seed
    assert audit.TABLE in {r[0] for r in new.execute("SELECT name FROM sqlite_master")}
    new.close(), old.close()


def test_rows_that_do_not_fit_leave_no_file(tmp_path):
    old = dbmod.build()
    old.executescript("""PRAGMA foreign_keys = OFF; CREATE TABLE T2 AS SELECT * FROM STAFF; DROP TABLE STAFF;
                         ALTER TABLE T2 RENAME TO STAFF; UPDATE STAFF SET role = 'Porter';""")
    path = tmp_path / "new.sqlite"
    assert not dbmod.carry_over(old, str(path)) and not path.exists()
    old.close()


# ---------------------------------------------------------------- access log, documentation pages, keep-awake

def test_access_log_repeats_and_only_grows(db, staff_id):
    audit.install(db)
    nurse, at = staff_id("Trần Thị B"), datetime(2026, 12, 22, 9, 0)
    case = db.execute("SELECT case_id, user_id FROM CARE_CASE LIMIT 1").fetchone()
    for minutes in (0, 1, audit.REPEAT_MIN - 1, audit.REPEAT_MIN):
        audit.viewed(db, nurse, at + timedelta(minutes=minutes), case)
    audit.viewed(db, nurse, at)
    rows = db.execute(f"SELECT action, case_id, user_id FROM {audit.TABLE}").fetchall()
    assert [r["action"] for r in rows] == ["case", "case", "list"]
    assert rows[0]["user_id"] == case["user_id"] and rows[2]["case_id"] is None
    for sql in (f"DELETE FROM {audit.TABLE}", f"UPDATE {audit.TABLE} SET staff_id = 'x'"):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(sql)


def test_the_list_of_routes_needs_the_team_password():
    assert all(gate.is_protected(p) for p in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"))


def test_keep_awake_runs_only_with_an_address(monkeypatch):
    assert keepalive.start(None) is None
    assert keepalive.ping("http://127.0.0.1:9") is False                                 # nothing listens: logged, not raised
