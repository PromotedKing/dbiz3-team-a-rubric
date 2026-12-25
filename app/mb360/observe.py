"""Monitoring after deployment (D-113, proposed; docs/build/measurement-plan.md), after the course deck "Monitoring and
Logging Standards" (DBIZ3, 25/11/2026). Standard library only: no new dependency (AGENTS.md §2).

- Logs: one JSON object per line on standard output (JSON Lines), UTC time ending in Z, level, service, env, version,
  a short fixed message, the request id. Routes are logged as their template ("/m/{user_id}/chat"), never the path, the
  query, a form, a cookie or a header: no mother's id, name, phone or health value in a log (OWASP Logging Cheat Sheet).
- Request id: taken from X-Request-Id when it is a plain token, created otherwise, returned in the response header and
  written in every log line of that request.
- Metrics: RED per route in the Prometheus text format at /metrics (http_requests_total, http_request_duration_seconds
  histogram, so p50 / p95 / p99 can be computed), plus the product measures of kpi.py as gauges. Labels are method,
  route template and status code only (bounded cardinality).
- Health: /livez (the process answers) and /readyz (the database answers, the templates are there) with honest status
  codes: 200 {"status": "pass"} or 503 {"status": "fail", "checks": …}.
"""
import contextvars
import json
import logging
import os
import re
import sys
import threading
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

SERVICE = "mb360"
VERSION = "1.0.0"          # pyproject.toml [project] version
BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
REQUEST_ID = contextvars.ContextVar("request_id", default=None)
_TOKEN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
LOG = logging.getLogger("mb360.http")


def env() -> str:
    return "production" if os.environ.get("RENDER") else "local"


# ---------------------------------------------------------------- logs

class JsonFormatter(logging.Formatter):
    """One JSON object per event. Extra fields come from `extra={"fields": {...}}`; only names in SAFE_FIELDS are kept."""
    SAFE_FIELDS = {"method", "route", "status", "duration_ms", "check", "category", "client", "output_check", "count"}

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{int(record.msecs):03d}Z",
            "level": "WARN" if record.levelname == "WARNING" else "FATAL" if record.levelname == "CRITICAL" else record.levelname,
            "service": SERVICE, "env": env(), "version": VERSION,
            "logger": record.name,
            "message": record.getMessage(),
        }
        rid = REQUEST_ID.get()
        if rid:
            entry["request_id"] = rid
        for key, value in (getattr(record, "fields", None) or {}).items():
            if key in self.SAFE_FIELDS:
                entry[key] = value
        if record.exc_info:
            etype, evalue, tb = record.exc_info
            entry["error"] = {"type": etype.__name__ if etype else None, "message": str(evalue)[:300],
                              "stack": "".join(traceback.format_exception(etype, evalue, tb))[-4000:]}
        return json.dumps(entry, ensure_ascii=False)


def configure_logging(level: str | None = None) -> None:
    """JSON lines on standard output for the "mb360" loggers. Production default INFO; MB360_LOG_LEVEL=DEBUG for a short time."""
    root = logging.getLogger("mb360")
    if any(getattr(h, "_mb360", False) for h in root.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler._mb360 = True
    root.addHandler(handler)
    root.setLevel((level or os.environ.get("MB360_LOG_LEVEL") or "INFO").upper())
    root.propagate = False


# ---------------------------------------------------------------- metrics

class Metrics:
    """RED metrics per route, kept in memory since the process started (a restart starts them again, as in Prometheus)."""

    def __init__(self):
        self._lock = threading.Lock()
        self.requests: dict[tuple[str, str, str], int] = {}
        self.durations: dict[str, list] = {}       # route → [bucket counts…, sum, count]
        self.started = time.time()

    def observe(self, method: str, route: str, status: int, seconds: float) -> None:
        with self._lock:
            key = (method, route, str(status))
            self.requests[key] = self.requests.get(key, 0) + 1
            d = self.durations.setdefault(route, [0] * len(BUCKETS) + [0.0, 0])
            for i, edge in enumerate(BUCKETS):
                if seconds <= edge:
                    d[i] += 1
            d[-2] += seconds
            d[-1] += 1

    def render(self, gauges: list[tuple[str, str, dict, float]] = ()) -> str:
        def labels(pairs: dict) -> str:
            if not pairs:
                return ""
            return "{" + ",".join(f'{k}="{_escape(v)}"' for k, v in pairs.items()) + "}"

        out = ["# HELP http_requests_total Requests answered, by method, route template and status code.",
               "# TYPE http_requests_total counter"]
        with self._lock:
            for (method, route, status), n in sorted(self.requests.items()):
                out.append(f"http_requests_total{labels({'method': method, 'route': route, 'status': status})} {n}")
            out += ["# HELP http_request_duration_seconds Time to answer a request, by route template.",
                    "# TYPE http_request_duration_seconds histogram"]
            for route, d in sorted(self.durations.items()):
                for edge, n in zip(BUCKETS, d):
                    out.append(f"http_request_duration_seconds_bucket{labels({'route': route, 'le': repr(edge)})} {n}")
                out.append(f"http_request_duration_seconds_bucket{labels({'route': route, 'le': '+Inf'})} {d[-1]}")
                out.append(f"http_request_duration_seconds_sum{labels({'route': route})} {d[-2]:.6f}")
                out.append(f"http_request_duration_seconds_count{labels({'route': route})} {d[-1]}")
        out += ["# HELP process_start_time_seconds Start time of the process since the Unix epoch.",
                "# TYPE process_start_time_seconds gauge", f"process_start_time_seconds {self.started:.0f}",
                "# HELP mb360_build_info Version of the running app.", "# TYPE mb360_build_info gauge",
                f"mb360_build_info{labels({'version': VERSION, 'env': env()})} 1"]
        seen = set()
        for name, help_text, pairs, value in gauges:
            if name not in seen:
                out += [f"# HELP {name} {help_text}", f"# TYPE {name} gauge"]
                seen.add(name)
            out.append(f"{name}{labels(pairs)} {value:g}" if value is not None else f"{name}{labels(pairs)} NaN")
        return "\n".join(out) + "\n"


def _escape(value) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


METRICS = Metrics()


def route_of(scope: dict) -> str:
    """The route template that answered ("/m/{user_id}/chat"), never the path: bounded labels, no ids (deck p. 6)."""
    route = scope.get("route")
    if route is not None and getattr(route, "path", None):
        return route.path
    path = scope.get("path", "")
    if path.startswith("/static/"):
        return "/static"
    if path.startswith("/m/"):           # answered before routing (the TCI session check): still the mother's app
        return "/m/{user_id}/*"
    if path.startswith("/staff/"):       # answered before routing (the team password)
        return "/staff/*"
    return "unmatched"


# ---------------------------------------------------------------- middleware

class ObserveMiddleware:
    """Pure ASGI middleware: request id, one access log line, RED metrics. Put outermost (outermost())."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        given = dict(scope.get("headers") or []).get(b"x-request-id", b"").decode("latin-1")
        rid = given if _TOKEN.match(given) else uuid.uuid4().hex
        REQUEST_ID.set(rid)
        start = time.perf_counter()
        status = {"code": 500}

        async def send_with_id(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                message.setdefault("headers", [])
                message["headers"] = list(message["headers"]) + [(b"x-request-id", rid.encode("latin-1"))]
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            status["code"] = 500
            raise
        finally:
            seconds = time.perf_counter() - start
            route = route_of(scope)
            method = scope.get("method", "GET")
            if route not in ("/metrics", "/livez", "/readyz", "/static", "/changes"):     # probes and files would drown the log
                level = logging.ERROR if status["code"] >= 500 else logging.INFO
                LOG.log(level, "request finished", extra={"fields": {"method": method, "route": route, "status": status["code"],
                                                                      "duration_ms": round(seconds * 1000, 1)}})
            METRICS.observe(method, route, status["code"], seconds)


def outermost(app) -> None:
    """Move ObserveMiddleware in front of every other middleware added later (mb360.server adds the TCI session and the
    password gate after create_app), so that their redirects and 401s are counted and carry the request id too."""
    mw = [m for m in app.user_middleware if m.cls is ObserveMiddleware]
    for m in mw:
        app.user_middleware.remove(m)
    app.user_middleware[:0] = mw[:1]


# ---------------------------------------------------------------- routes

def install(app, conn, kpi_gauges=None) -> None:
    """Adds the middleware, /metrics, /livez and /readyz. `kpi_gauges()` returns the product measures (kpi.gauges)."""
    from fastapi.responses import JSONResponse, PlainTextResponse

    app.add_middleware(ObserveMiddleware)
    templates = Path(__file__).parent / "templates"

    @app.get("/livez", include_in_schema=False)
    def livez():
        return JSONResponse({"status": "pass"})

    @app.get("/readyz", include_in_schema=False)
    def readyz():
        checks = {}
        try:
            conn.execute("SELECT 1 FROM USER_ACCOUNT LIMIT 1").fetchall()
        except Exception as exc:              # noqa: BLE001 - any failure means not ready
            checks["database"] = type(exc).__name__
        if not (templates / "staff_base.html").exists():
            checks["templates"] = "missing"
        if checks:
            LOG.warning("not ready", extra={"fields": {"check": ",".join(sorted(checks))}})
            return JSONResponse({"status": "fail", "checks": checks}, status_code=503)
        return JSONResponse({"status": "pass"})

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        gauges = []
        if kpi_gauges:
            try:
                gauges = kpi_gauges()
            except Exception:                 # noqa: BLE001 - RED metrics must still be served
                LOG.exception("product measures failed")
        return PlainTextResponse(METRICS.render(gauges), media_type="text/plain; version=0.0.4; charset=utf-8")
