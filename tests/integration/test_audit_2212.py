"""Audit of 22/12/2026 (D-172 – D-174, proposed), through the pages."""
import uuid

from mb360 import audit, persona
from mb360.acc import entry
from mb360.bot import pace
from mb360.tml import diary
from tests.integration.helpers import vi
from tests.integration.test_server_restart import open_from_tci, start  # noqa: F401 (fixture)

HEAD_NURSE_SQL = "SELECT staff_id FROM STAFF WHERE is_head_nurse = 1"


def test_a_photo_opens_only_for_its_mother(start, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(diary, "MEDIA_DIR", tmp_path / "media")
    server, client = start()
    open_from_tci(client, server)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    r = client.post(f"/m/{persona.USER}/diary", data={"text": "Hôm nay vui"}, files={"photos": ("a.png", png, "image/png")})
    assert r.status_code == 303
    rel = server.conn.execute("SELECT file FROM DIARY_IMAGE ORDER BY rowid DESC LIMIT 1").fetchone()[0]
    mine = client.get(f"/media/{rel}")
    assert mine.status_code == 200 and mine.content == png and mine.headers["cache-control"] == "no-store"
    (tmp_path / "media" / "other.png").write_bytes(png)
    assert client.get("/media/other.png").status_code == 404                      # a file that is not hers
    cookie = client.cookies[entry.COOKIE]
    client.cookies.clear()
    assert client.get(f"/media/{rel}").status_code == 404
    client.cookies.set(entry.COOKIE, cookie)
    server.conn.execute("UPDATE SESSION SET created_at = '2020-01-01 00:00', expires_at = '2020-01-01 01:00'")
    assert client.get(f"/media/{rel}").status_code == 404


def test_a_large_form_is_refused_by_the_server(start):  # noqa: F811
    server, client = start()
    open_from_tci(client, server)
    r = client.post(f"/m/{persona.USER}/chat", data={"text": "x" * (1024 * 1024 + 1)})
    assert r.status_code == 413 and client.get("/readyz").status_code == 200


def test_the_access_log_outlives_the_reset(start):  # noqa: F811
    server, client = start()
    head = server.conn.execute(HEAD_NURSE_SQL).fetchone()[0]
    client.get(f"/staff/{head}/cases")
    n = server.conn.execute(f"SELECT COUNT(*) FROM {audit.TABLE}").fetchone()[0]
    assert n == 1 and client.post("/showcase/reset").status_code == 303
    assert server.conn.execute(f"SELECT COUNT(*) FROM {audit.TABLE}").fetchone()[0] == n


def test_many_questions_wait_but_a_danger_sign_never_does(client, db, user_id):
    lan = user_id("tci-000123")
    for i in range(pace.PER_MOTHER):
        assert client.post(f"/m/{lan}/chat", data={"text": f"Mẹ bầu ăn được {i + 2} quả trứng không"}).status_code == 303
    r = client.post(f"/m/{lan}/chat", data={"text": "Mẹ bầu uống sữa gì"})
    assert r.status_code == 429 and vi("Many questions were sent in a short time. Wait a minute, then send this one again.") in r.text
    assert 'value="Mẹ bầu uống sữa gì"' in r.text                                 # kept, to send again
    r = client.post(f"/m/{lan}/chat", data={"text": "thai máy yếu hẳn"})
    assert r.status_code == 303 and vi("Connect to nurse") in client.get(r.headers["location"]).text


def test_the_consent_screen_names_the_outside_ai_service(client):
    page = client.post("/tci/open", data={"tci_account_ref": "tci-new", "full_name": "Lê Thị Thử", "phone": "0900000000",
                                          "date_of_birth": "1995-01-01", "record_code": "TC-99999", "sex": "Female"})
    assert page.status_code == 200 and "data-ai-notice" in page.text and "Groq" in page.text


def test_opening_and_acting_on_a_case_is_logged(client, db):
    head = db.execute(HEAD_NURSE_SQL).fetchone()[0]
    case = db.execute("SELECT case_id, user_id FROM CARE_CASE WHERE status = 'Not viewed' LIMIT 1").fetchone()
    client.get(f"/staff/{head}/cases/{case['case_id']}")
    log = [tuple(r) for r in db.execute(f"SELECT staff_id, action, case_id, user_id FROM {audit.TABLE}")]
    assert (head, "case", case["case_id"], case["user_id"]) in log


def test_a_longer_list_needs_few_more_statements(client, db):
    """The assign page read every case again for each waiting case; the case list asked for each symptom and answer."""
    head = db.execute(HEAD_NURSE_SQL).fetchone()[0]
    base = dict(db.execute("SELECT * FROM CARE_CASE WHERE metric_report_id IS NOT NULL LIMIT 1").fetchone())
    report = dict(db.execute("SELECT * FROM METRIC_REPORT WHERE report_id = ?", (base["metric_report_id"],)).fetchone())
    record = dict(db.execute("SELECT * FROM HEALTH_METRIC_RECORD WHERE record_id = ?", (report["health_metric_record_id"],)).fetchone())

    def add(table, row):
        db.execute(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))

    def statements(page):
        client.get(f"/staff/{head}/{page}")                                        # writes the moves that fell due
        seen = []
        db.set_trace_callback(seen.append)
        assert client.get(f"/staff/{head}/{page}").status_code == 200
        db.set_trace_callback(None)
        return len(seen)

    before = {page: statements(page) for page in ("cases", "assign")}
    for _ in range(30):
        rid, cid, hid = (str(uuid.uuid4()) for _ in range(3))
        add("HEALTH_METRIC_RECORD", record | {"record_id": hid})
        add("METRIC_REPORT", report | {"report_id": rid, "health_metric_record_id": hid, "report_code": "T" + rid[:8]})
        add("CARE_CASE", base | {"case_id": cid, "metric_report_id": rid,
                          "status": "Not viewed", "assigned_doctor_id": None, "claimed_by": None, "claimed_at": None})
    db.commit()
    for page, n in before.items():
        assert statements(page) - n < 30 * 32, page
