"""Minimal sign-in of the hosted app (D-82): HTTP Basic with one shared password from the environment, for the pages only the
team needs. Without a password they are open on a team machine and closed on the hosting platform, so a forgotten setting
never exposes them. D-205 (proposed): the clinical web, the account list and "Start again" no longer ask, so that the
lecturers type nothing; every mother and case there is invented. To ask again, put "/staff", "/showcase" and
"/tci/accounts" back in PROTECTED. Real staff accounts stay open until spec-CLI §10 Q11 is answered."""
import base64
import secrets

PROTECTED = ("/metrics",                                             # /metrics: D-113, the scraper sends the team password
             "/docs", "/redoc", "/openapi.json")                     # the list of every route is for the team (D-173)


def is_protected(path: str) -> bool:
    return any(path == p or path.startswith(p + "/") for p in PROTECTED)


def allowed(authorization: str | None, password: str | None, hosted: bool) -> bool:
    if not password:
        return not hosted
    scheme, _, value = (authorization or "").partition(" ")
    if scheme.lower() != "basic":
        return False
    try:
        _, _, given = base64.b64decode(value, validate=True).decode("utf-8").partition(":")
    except ValueError:
        return False
    return secrets.compare_digest(given.encode("utf-8"), password.encode("utf-8"))
