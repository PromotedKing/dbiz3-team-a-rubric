"""The v1.0.0 mother app: `python -m uvicorn mb360.server:app --app-dir app`. Real clock, sample mother, TCI session checked on every
sub-app page, data kept in a local file between restarts. mb360.main stays the plain app that the tests build.
On the hosting platform (render.yaml, RENDER is set there): see docs/build/adr-hosting.md."""
import os
import threading
from contextlib import nullcontext
from pathlib import Path

from fastapi import Request
from fastapi.responses import RedirectResponse, Response

from . import audit, bodyfirst, clock, gate, keepalive, observe, persona, serial, ui
from . import db as dbmod
from .acc import entry
from .bot import llm
from .cli import routes as cli_routes
from .main import create_app
from .tml import diary

STATIC = Path(__file__).parent / "static"
DB_FILE = Path(os.environ.get("MB360_DB") or Path(__file__).resolve().parents[2] / ".local" / "mb360-app.sqlite")


def _open():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    if DB_FILE.exists():
        conn = dbmod.open_file(str(DB_FILE))
        if dbmod.matches_schema(conn):
            return conn
        kept = dbmod.carry_over(conn, str(DB_FILE) + ".new")     # D-173 (proposed): what the testers wrote moves to the new schema
        conn.close()                       # built before a schema change (a table, e.g. D-130 RESPONSE_RULE, or a column,
                                           # e.g. D-168 STAFF_SHIFT.checkin_grace_min — R15, or D-153 CONSENT_RECORD.mood_sharing): keep it aside
        DB_FILE.replace(DB_FILE.with_name(DB_FILE.name + ".old"))
        if kept:
            os.replace(str(DB_FILE) + ".new", DB_FILE)
            return dbmod.open_file(str(DB_FILE))           # otherwise start again from the sample data
    conn = dbmod.build(str(DB_FILE))
    ui.DATA_SINCE = clock.now().strftime("%Y-%m-%d %H:%M")   # QA BUG-28 (D-124): testers see when the demo data began
    persona.install(conn, clock.now(), sample_alerts=False)   # D-181 (proposed)
    persona.onboard(conn, clock.now())     # D-100: a restart must not send her through consent and setup again
    persona.start_shift(conn, clock.now())
    return conn


HOSTED = bool(os.environ.get("RENDER"))
STAFF_PASSWORD = os.environ.get("MB360_STAFF_PASSWORD")

observe.configure_logging()            # D-113: JSON lines on standard output
clock.use_live()
entry.SECURE_COOKIE = HOSTED
llm.use_fallback(llm.LocalAnswers)
ui.SHOWCASE = True
conn = _open()
app = create_app(conn)
persona.hide(conn)                     # D-204 (proposed): after create_app, which adds missing demo accounts again
# QA BUG-32 (D-121 proposed): an unsigned TCI identity ("Simulate another TCI account") is accepted only from the team
app.state.trusted_tester = lambda request: gate.allowed(request.headers.get("authorization"), STAFF_PASSWORD, HOSTED)


@app.middleware("http")
async def tci_session(request: Request, call_next):
    """ACC FR-015: every sub-app page needs the session opened from the TCI app; otherwise S-043."""
    parts = request.url.path.split("/")
    if parts[1] == "media" and not _her_file(request, "/".join(parts[2:])):       # D-173 (proposed): photos too
        return Response(status_code=404)
    if len(parts) > 2 and parts[1] == "m" and not entry.valid_session(conn, request.cookies.get(entry.COOKIE), parts[2], clock.now()):
        # a chat question runs outside public_internet's lock (serial.py), and reopening the session writes and commits
        async with serial.LOCK if serial.locks_itself(request.method, request.url.path) else nullcontext():
            reopened = _reopen(request, parts[2])
        if reopened:
            return reopened
        if len(parts) > 3 and parts[3] == "appointments":
            return Response(status_code=404)
        return RedirectResponse("/session-expired", status_code=303)
    return await call_next(request)


def _her_file(request: Request, path: str) -> bool:
    token = request.cookies.get(entry.COOKIE)
    row = conn.execute("SELECT user_id FROM SESSION WHERE session_token = ?", (token,)).fetchone() if token else None
    return row is not None and entry.valid_session(conn, token, row["user_id"], clock.now()) and diary.is_hers(conn, row["user_id"], path)


def _reopen(request: Request, user_id: str):
    """D-100 (proposed): the sub-app session is gone (it expired, or the hosted app restarted) but the simulated TCI app is
    still signed in to this mother, who has already agreed: the TCI app opens the sub-app again, as it would on a phone,
    instead of S-043. A GET goes on to the page asked for; a POST goes back to the page it came from (its form is not
    replayed). Anyone else still gets S-043."""
    account = getattr(app.state, "tci_account", None)
    host = account(request) if account else None
    if host is None or host["user_id"] != user_id or not entry.has_consent(conn, user_id):
        return None
    token = entry.reopen(conn, user_id, clock.now())
    back = request.headers.get("referer", "")
    target = request.url.path if request.method == "GET" else (
        back.split(str(request.base_url).rstrip("/"), 1)[-1] if back.startswith(str(request.base_url)) else f"/m/{user_id}/home")
    response = RedirectResponse(target + (f"?{request.url.query}" if request.method == "GET" and request.url.query else ""), status_code=303)
    response.set_cookie(entry.COOKIE, token, httponly=True, samesite="lax", secure=entry.SECURE_COOKIE)
    return response


@app.middleware("http")
async def public_internet(request: Request, call_next):
    """D-82: password on the pages only the team needs (D-205), and a demo that search engines leave out."""
    if gate.is_protected(request.url.path) and not gate.allowed(request.headers.get("authorization"), STAFF_PASSWORD, HOSTED):
        return Response("Cần mật khẩu của nhóm.", status_code=401, media_type="text/plain; charset=utf-8",
                        headers={"WWW-Authenticate": 'Basic realm="Mother & Baby 360", charset="UTF-8"'})
    if request.url.path.startswith("/static/") or request.url.path == "/livez" or serial.locks_itself(request.method, request.url.path):
        response = await call_next(request)
    else:
        async with serial.LOCK:      # one SQLite connection: parallel requests must not mix their transactions
            response = await call_next(request)
    response.headers["X-Robots-Tag"] = "noindex"
    if request.url.path.startswith("/static/"):      # D-181 (proposed): a page change no longer fetches the CSS and JS again
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if "v=" in request.url.query else "public, max-age=3600"
    if HOSTED:                                       # QA BUG-20: HTTPS only, on the hosted app
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


app.add_middleware(bodyfirst.BodyFirst)      # D-172 (proposed): outside public_internet, so a slow form does not hold serial.LOCK
observe.outermost(app)                  # D-113: the request id and the metrics also cover the two middlewares above


@app.get("/sw.js")
def service_worker():
    return Response((STATIC / "sw.js").read_text(encoding="utf-8"), media_type="text/javascript", headers={"Service-Worker-Allowed": "/"})


@app.post("/showcase/reset")
def reset_sample_data():
    """Empties the database and adds the sample data again, as at a new start; then the sign-in screen (D-208, proposed)."""
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall():
            if name != audit.TABLE:                          # D-174: the access log only grows
                conn.execute(f'DELETE FROM "{name}"')
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
    dbmod.load_seed(conn)
    persona.install(conn, clock.now(), sample_alerts=False)   # D-181 (proposed)
    persona.onboard(conn, clock.now())
    persona.start_shift(conn, clock.now())
    persona.hide(conn)
    response = RedirectResponse("/tci", status_code=303)
    for cookie in (entry.COOKIE, "tci_demo_account", "mb360_skipped_visits"):
        response.delete_cookie(cookie)
    return response


threading.Thread(target=ui.warm, args=(cli_routes.TEMPLATES,), daemon=True).start()      # D-207 (proposed)
keepalive.start(os.environ.get("RENDER_EXTERNAL_URL") if HOSTED else None)      # D-173 (proposed); the platform sets the address
