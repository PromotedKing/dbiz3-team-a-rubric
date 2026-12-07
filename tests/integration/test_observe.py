"""D-113 (proposed): monitoring after deployment, after the DBIZ3 deck "Monitoring and Logging Standards" (25/11/2026):
JSON logs with a request id and no personal data, RED metrics per route template, honest health checks."""
import json
import logging
import re
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient

from mb360 import gate, main, observe


def test_livez_and_readyz_pass(client):
    for path in ("/livez", "/readyz"):
        r = client.get(path)
        assert r.status_code == 200 and r.json() == {"status": "pass"}


def test_readyz_fails_honestly_when_the_database_is_gone(db):
    app = main.create_app(db)
    db.close()
    r = TestClient(app).get("/readyz")
    assert r.status_code == 503
    assert r.json()["status"] == "fail" and "database" in r.json()["checks"]
    assert TestClient(app).get("/livez").status_code == 200          # liveness checks nothing outside the process


def test_request_id_is_kept_or_made(client):
    assert client.get("/livez", headers={"X-Request-Id": "req_7f3a9c"}).headers["x-request-id"] == "req_7f3a9c"
    made = client.get("/livez", headers={"X-Request-Id": "bad id with spaces; drop table"}).headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f]{32}", made)


def test_metrics_use_route_templates_not_paths(client, user_id):
    uid = user_id("tci-000123")
    client.get(f"/m/{uid}/home")
    client.get("/no-such-page")
    text = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/m/{user_id}/home",status="200"}' in text
    assert 'route="unmatched",status="404"' in text
    assert 'http_request_duration_seconds_bucket{route="/m/{user_id}/home",le="+Inf"}' in text
    assert uid not in text                                            # no id in a label (cardinality, privacy)
    assert "# TYPE http_requests_total counter" in text and "# TYPE http_request_duration_seconds histogram" in text


def test_metrics_carry_the_product_measures(client):
    text = client.get("/metrics").text
    for name in ("mb360_cases_open", "mb360_above_threshold_response_within_target_ratio", "mb360_chat_questions",
                 "mb360_chat_handoff_offered", "mb360_mothers_set_up"):
        assert f"# TYPE {name} gauge" in text, name


def test_an_unexpected_error_is_counted_as_500_and_logged_with_its_stack(db):
    app = main.create_app(db)

    @app.get("/boom")
    def boom():
        raise RuntimeError("kaboom")

    lines = []

    class Keep(logging.Handler):
        def emit(self, record):
            lines.append(observe.JsonFormatter().format(record))

    keep = Keep()
    logging.getLogger("mb360").addHandler(keep)
    try:
        r = TestClient(app, raise_server_exceptions=False).get("/boom", headers={"X-Request-Id": "req_boom"})
    finally:
        logging.getLogger("mb360").removeHandler(keep)
    assert r.status_code == 500
    assert 'route="/boom",status="500"' in TestClient(app).get("/metrics").text
    errors = [json.loads(x) for x in lines if '"ERROR"' in x]
    assert any(e.get("error", {}).get("type") == "RuntimeError" and "kaboom" in e["error"]["stack"] for e in errors)
    access = next(e for e in errors if e["message"] == "request finished")
    assert access["request_id"] == "req_boom" and access["status"] == 500 and access["route"] == "/boom"


def test_log_line_has_the_required_fields_and_drops_unknown_ones():
    record = logging.LogRecord("mb360.http", logging.WARNING, __file__, 1, "Upload retry", None, None)
    record.fields = {"route": "/m/{user_id}/chat", "status": 200, "phone": "0900000000", "text": "em bị ra máu"}
    observe.REQUEST_ID.set("req_1")
    entry = json.loads(observe.JsonFormatter().format(record))
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", entry["timestamp"])
    assert entry["level"] == "WARN" and entry["service"] == "mb360" and entry["env"] in ("local", "production")
    assert entry["version"] and entry["message"] == "Upload retry" and entry["request_id"] == "req_1"
    assert "phone" not in entry and "text" not in entry               # never personal or health data (OWASP)


def test_observe_middleware_goes_in_front_of_later_ones(db):
    app = main.create_app(db)

    @app.middleware("http")
    async def later(request, call_next):
        return await call_next(request)

    assert app.user_middleware[0].cls is not observe.ObserveMiddleware
    observe.outermost(app)
    assert app.user_middleware[0].cls is observe.ObserveMiddleware
    assert sum(m.cls is observe.ObserveMiddleware for m in app.user_middleware) == 1


def test_metrics_need_the_team_password_on_the_hosted_app():
    assert gate.is_protected("/metrics")
    assert not gate.is_protected("/livez") and not gate.is_protected("/readyz")


def test_render_checks_readiness_and_drops_the_raw_access_log():
    from pathlib import Path
    blueprint = (Path(__file__).resolve().parents[2] / "render.yaml").read_text(encoding="utf-8")
    assert "healthCheckPath: /readyz" in blueprint and "--no-access-log" in blueprint
