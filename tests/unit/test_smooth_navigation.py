"""D-142 (proposed): screens change like a phone app — the next page is fetched while the finger is still down, the
screen slides (or fades between tabs), an edge swipe goes back. Fetching a page early is only safe for a page that
changes nothing when it opens, so the crawl below checks that the one page that does is outside the rules."""
import json
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[2] / "app" / "mb360" / "static"
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
HEAD_NURSE = "Hoàng Thị Yến"


def rules(page: str) -> dict:
    m = re.search(r'<script type="speculationrules">(.*?)</script>', page, re.S)
    assert m, "no speculation rules on the page"
    return json.loads(m.group(1))


def prefetchable(path: str) -> bool:
    """The same test as the rules and app.js: sub-app or clinical web, never a page that marks an answer read."""
    return bool(re.match(r"^/(m|staff)/", path)) and not re.match(r"^/m/[^/]+/(notices|reports|cases)/[^/]+", path)


def test_the_mother_and_staff_pages_carry_the_prefetch_rules(client, user_id, staff_id):
    lan = user_id("tci-000123")
    for page in (client.get(f"/m/{lan}/home").text, client.get(f"/staff/{staff_id(HEAD_NURSE)}/cases").text):
        r = rules(page)["prefetch"]
        text = json.dumps(r)
        assert all(f'"/m/*/{p}/*"' in text for p in ("notices", "reports", "cases")) and "[data-no-prefetch]" in text
        assert {x["eagerness"] for x in r} <= {"moderate", "conservative"}      # D-207: on hover; an old copy is dropped at the next change (GET /changes)


def test_a_notification_card_is_never_fetched_early(client, user_id):
    lan = user_id("tci-000123")
    page = client.get(f"/m/{lan}/notices").text
    cards = re.findall(r'<a href="/m/[^"]+/notices/[^"]+"[^>]*>', page)
    assert cards and all("data-no-prefetch" in c for c in cards)


def test_only_pages_outside_the_rules_change_data_when_opened(client, db, user_id, staff_id):
    """Every GET link reachable from the mother's home and the clinical web, opened once: a page that writes to the
    database must not be one the rules may fetch early."""
    lan = user_id("tci-000123")
    queue = [f"/m/{lan}/home", f"/staff/{staff_id(HEAD_NURSE)}/cases?status=All&scope=all",
             f"/staff/{staff_id('Trần Thị B')}/board"]
    seen, per_pattern, writers = set(), {}, []

    def writes():
        """Rows written, without the access log (D-174): a page fetched early did show the case to that computer."""
        return db.total_changes - db.execute("SELECT COUNT(*) FROM ACCESS_LOG").fetchone()[0]
    while queue and len(seen) < 160:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        before = writes()
        r = client.get(url)
        if writes() != before:
            writers.append(url)
        if r.status_code in (302, 303, 307) and r.headers["location"].startswith("/"):
            queue.append(r.headers["location"])
        if "text/html" not in r.headers.get("content-type", ""):
            continue
        for href in re.findall(r'href="(/[^"#]*)"', r.text):
            href = href.replace("&amp;", "&")
            pattern = re.sub(UUID, "{id}", href.split("?")[0])
            if href in seen or href.startswith(("/static", "/media")) or per_pattern.get(pattern, 0) >= 2:
                continue
            per_pattern[pattern] = per_pattern.get(pattern, 0) + 1
            queue.append(href)
    assert len(seen) >= 30
    assert writers, "the crawl should reach a notification"
    assert not [u for u in writers if prefetchable(u.split("?")[0])], writers


def test_screens_slide_fade_and_follow_the_finger():
    css = (STATIC / "tci.css").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "@view-transition{navigation:auto}" in css
    for nav in ("push", "pop", "swipe", "tab", "same"):
        assert f"html[data-nav={nav}]" in css, nav
    assert "translateX(100%)" in css and ".nav-wait" in css and ".scr.dragging" in css
    assert re.search(r"prefers-reduced-motion:reduce\)\{::view-transition-group\(\*\)", css)
    assert '"pointerdown"' in js and "speculationrules" in js and r"\/(notices|reports|cases)\/" in js
    assert "touchstart" in js and 'store(NAV, "swipe")' in js and "navigationType" in js
    staff = (STATIC / "staff.css").read_text(encoding="utf-8")
    assert "@view-transition { navigation: auto; }" in staff and "view-transition-name: staff-nav" in staff
