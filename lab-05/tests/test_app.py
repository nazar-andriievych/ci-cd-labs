"""What must hold before an image is built. No Docker, no database, no network.

Adapted from my lab-03/tests/test_app.py; the metrics and log tests are new.
"""
import io
import json
import logging

import pytest

import app


@pytest.fixture
def client():
    # Not TESTING: that would raise the app's crash here instead of answering 500.
    return app.app.test_client()


def value(name, **labels):
    return app.REGISTRY.get_sample_value(name, labels) or 0


def test_health_is_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.data.decode().strip() == "ok"


def test_cats_are_served_and_counted_by_route(client):
    before = value("app_requests_total", route="/cats", status="200")
    assert client.get("/cats?page=2").get_json()["cats"]
    assert value("app_requests_total", route="/cats", status="200") == before + 1


def test_a_wrong_url_is_a_404_and_not_our_error(client):
    errors = value("app_errors_total")
    before = value("app_requests_total", route="unmatched", status="404")
    assert client.get("/nope").status_code == 404
    assert value("app_requests_total", route="unmatched", status="404") == before + 1
    assert value("app_errors_total") == errors


def test_a_crash_moves_the_error_counter(client, monkeypatch):
    monkeypatch.setattr(app, "CATALOGUE", None)
    errors = value("app_errors_total")
    assert client.get("/cats").status_code == 500
    assert value("app_errors_total") == errors + 1


def test_the_request_id_is_kept_or_invented(client):
    r = client.get("/cats", headers={"X-Request-ID": "from-caller"})
    assert r.headers["X-Request-ID"] == "from-caller"
    assert client.get("/cats").headers["X-Request-ID"]


def test_every_log_line_is_json_with_the_same_id(client, monkeypatch, caplog):
    out = io.StringIO()
    handler = logging.StreamHandler(out)
    handler.setFormatter(app.JSONFormatter())
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(logging.getLogger(), "handlers", [handler])
    client.get("/cats", headers={"X-Request-ID": "one-id"})
    lines = [json.loads(line) for line in out.getvalue().splitlines()]
    assert [line["msg"] for line in lines] == ["request started", "request finished"]
    assert {line["request_id"] for line in lines} == {"one-id"}
