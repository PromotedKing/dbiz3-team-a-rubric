"""26/12/2026 (Sang): the clinical web opens without a password (D-205), every screen hears of a change by itself (D-206),
and pages are ready before the tap (D-207). All proposed."""
import json
import re

import pytest
from fastapi.testclient import TestClient

from mb360 import gate
from tests.integration.test_server_restart import start  # noqa: F401 (fixture)
from tests.unit.test_smooth_navigation import UUID

LAN, NURSE, HEAD, DOCTOR = "tci-000123", "Trần Thị B", "Hoàng Thị Yến", "Nguyễn Văn A"
SYMPTOM = {"metric": "Symptom", "symptoms": ["Palpitations"], "measured_at": "2026-09-27T09:30"}


def page_version(html: str) -> str | None:
    m = re.search(r'<meta name="mb360-version" content="([^"]+)">', html)
    return m and m.group(1)


def test_the_lecturers_type_no_password_on_the_hosted_app(start, monkeypatch):
    server, client = start()
    monkeypatch.setattr(server, "HOSTED", True)
    monkeypatch.setattr(server, "STAFF_PASSWORD", "a-password")
    monkeypatch.setattr(server.app.state, "trusted_tester", lambda request: gate.allowed(request.headers.get("authorization"), "a-password", True))
    assert client.get("/staff").status_code == 200 and client.get("/tci/accounts").status_code == 200
    nurse = server.conn.execute("SELECT staff_id FROM STAFF WHERE role = 'Nurse' AND is_head_nurse = 0 ORDER BY rowid LIMIT 1").fetchone()[0]
    assert client.get(f"/staff/{nurse}/cases").status_code == 200
    # what only the team needs still asks
    assert all(client.get(p).status_code == 401 for p in ("/metrics", "/docs", "/openapi.json"))
    # an identity without a code makes a new invented mother; the code of an existing one is still refused unsigned
    invented = {"full_name": "Lê Thị Thử", "date_of_birth": "1996-01-01", "sex": "Female", "phone": "0900000000"}
    assert client.post("/tci/open", data=invented).status_code == 200
    assert client.post("/tci/open", data=invented | {"tci_account_ref": LAN}).status_code == 403


def test_starting_again_asks_first(start):
    """Without the password anybody can press it, and it empties the demo for everyone."""
    _, client = start()
    form = re.search(r'<form method="post" action="/showcase/reset"[^>]*>', client.get("/tci/accounts").text).group(0)
    assert "confirm(" in form


def test_a_report_changes_the_version_and_drops_the_pages_fetched_early(client, user_id):
    lan = user_id(LAN)
    seen = page_version(client.get(f"/m/{lan}/home").text)
    quiet = client.get("/changes", params={"v": seen})
    assert quiet.text == seen and "clear-site-data" not in quiet.headers and quiet.headers["cache-control"] == "no-store"
    assert client.post(f"/m/{lan}/report", data=SYMPTOM).status_code == 303
    news = client.get("/changes", params={"v": seen})
    assert news.text != seen and news.headers["clear-site-data"] == '"prefetchCache"'


def test_opening_a_page_again_is_not_a_change(client, user_id, staff_id):
    """Otherwise two open screens would make each other load for ever. Every page linked from the first screen of each role."""
    starts = [f"/m/{user_id(LAN)}/home"] + [f"/staff/{staff_id(n)}/dashboard" for n in (NURSE, HEAD, DOCTOR)]
    urls = list(starts)
    for first in starts:
        found, kinds = re.findall(r'href="(/(?:m|staff)/[^"#]*)"', client.get(first).text), set()
        for u in (h.replace("&amp;", "&") for h in found):
            kind = re.sub(UUID, "{id}", u.split("?")[0])
            if kind not in kinds:
                kinds.add(kind)
                urls.append(u)
    assert len(urls) > 20
    for u in urls:
        client.get(u)
    for u in urls:
        before = client.get("/changes").text
        client.get(u)
        assert client.get("/changes").text == before, u


@pytest.mark.parametrize("path", ["home", "timeline", "chat", "notices", "profile", "health", "my-reports", "report", "diary/new", "instructions"])
def test_every_screen_of_the_mother_listens(client, user_id, path):
    assert page_version(client.get(f"/m/{user_id(LAN)}/{path}").text)


@pytest.mark.parametrize("path", ["dashboard", "cases", "notifications", "roster", "metrics", "end-shift"])
def test_every_page_of_the_clinical_web_listens(client, staff_id, path):
    assert page_version(client.get(f"/staff/{staff_id(HEAD)}/{path}").text)


def test_a_form_sent_back_with_errors_is_never_replaced(client, user_id):
    """It answers a POST: loading its address again would lose what she typed."""
    r = client.post(f"/m/{user_id(LAN)}/report", data=SYMPTOM | {"symptoms": []})
    assert r.status_code == 422 and page_version(r.text) is None


def test_the_news_banner_comes_with_every_screen(client, db, user_id):
    lan = user_id(LAN)
    page = client.get(f"/m/{lan}/profile").text
    n = db.execute("SELECT COUNT(*) FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL", (lan,)).fetchone()[0]
    m = re.search(r'<template data-news="(\d+)">(.*?)</template>', page, re.S)
    assert m and (int(m.group(1)) > 0) == (n > 0) and f'href="/m/{lan}/notices"' in m.group(2)


def test_templates_are_compiled_once_for_every_module():
    """The first visitor after a restart does not wait for them (each module has its own Jinja environment)."""
    from mb360 import main, ui
    from mb360.cli import routes
    ui.warm(routes.TEMPLATES)
    kept = len(ui.COMPILED.kept)
    main.TEMPLATES.env.cache.clear()
    main.TEMPLATES.env.get_template("home.html")
    assert kept >= 80 and len(ui.COMPILED.kept) == kept


def test_passing_the_mouse_over_a_case_is_not_in_the_access_log(client, staff_id):
    """D-174: opening the page of a case or of a mother is logged, so these two are fetched only when the button goes down."""
    page = client.get(f"/staff/{staff_id(HEAD)}/cases").text
    hover, press = json.loads(re.search(r'<script type="speculationrules">(.*?)</script>', page, re.S).group(1))["prefetch"]
    kept_out = {c["not"].get("href_matches") for c in hover["where"]["and"] if "not" in c}
    logged = {"/staff/*/cases/*", "/staff/*/mothers/*"}
    assert hover["eagerness"] == "moderate" and logged <= kept_out
    assert press["eagerness"] == "conservative" and {c["href_matches"] for c in press["where"]["and"][0]["or"]} == logged
