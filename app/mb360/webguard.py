"""Web hardening after the QA report of 17/12/2026 (D-121, proposed).

- BUG-20: a form sent from another site is refused. Staff pages use HTTP Basic (D-82), which the browser sends again on its
  own, so without this check a page elsewhere could close a case. The browser names the sending page in `Origin` (or, for
  older browsers, `Referer`); a POST whose sender is another host gets 403. A request with neither header (a script, the
  tests) is let through: the check protects a signed-in browser, not the API.
- BUG-20: security headers on every response (HSTS is added by mb360.server on the hosted app); pages with a mother's
  or a case's data are not kept in the browser cache.
- BUG-32: the identity the simulated TCI app posts to /tci/open and /tci/consent is signed, so a stranger cannot open
  another mother's sub-app by typing her TCI account code (spec-ACC §10 Q9 stays open for the real TCI app).
"""
import hashlib
import hmac
import secrets
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import Response

_KEY = secrets.token_bytes(32)       # new at each start, like the hosted database (adr-hosting.md)
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
PRIVATE = ("/m/", "/staff", "/media/")   # pages and photos with a mother's or a case's data: not cached


def foreign_sender(request: Request) -> bool:
    """The form came from a page on another host."""
    sender = request.headers.get("origin") or request.headers.get("referer")
    if not sender or sender == "null":
        return sender == "null"      # an opaque origin (sandboxed frame, file) is never our page
    return urlsplit(sender).netloc.lower() != (request.headers.get("host") or request.url.netloc).lower()


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.method in UNSAFE and foreign_sender(request):
            return Response("Yêu cầu bị từ chối: biểu mẫu được gửi từ một trang khác.", status_code=403,
                            media_type="text/plain; charset=utf-8")
        response = await call_next(request)
        h = response.headers
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("X-Frame-Options", "DENY")
        h.setdefault("Content-Security-Policy", "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'")
        h.setdefault("Referrer-Policy", "same-origin")
        if request.url.path.startswith(PRIVATE) and not request.url.path.startswith("/static/"):
            h["Cache-Control"] = "no-store"
        return response


# --- BUG-32: signed TCI identity -------------------------------------------------------------------------------------

def sign_identity(fields: tuple[str, ...], values) -> str:
    """HMAC of the identity fields in a fixed order; `values` is a mapping or a sqlite3.Row."""
    def get(k):
        try:
            return str(values[k] or "").strip()
        except (KeyError, IndexError):
            return ""
    payload = "\x1f".join(get(k) for k in fields)
    return hmac.new(_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def identity_is_signed(fields: tuple[str, ...], values, signature: str | None) -> bool:
    return bool(signature) and hmac.compare_digest(sign_identity(fields, values), signature)
