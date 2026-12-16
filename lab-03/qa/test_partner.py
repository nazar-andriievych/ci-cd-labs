"""Scenarios of our own, beside the five in test_smoke.py.

What happens when the partner misbehaves, and where the counter really lives. Driven over
HTTP only, like the given suite: nothing here imports the app. The matrix runs every case
twice, without the partner and with it (QA_PROFILE=partner), and each case asserts the
outcome that applies to the stack it is in.
"""
import os
import time

import requests

BASE = os.environ.get("QA_BASE_URL", "http://localhost:8080")
PARTNER = os.environ.get("QA_PROFILE", "") == "partner"


def test_broken_partner_surfaces_as_502():
    """A 500 from the partner reaches the shopper as our 502, never as a 500 of our own."""
    r = requests.get(f"{BASE}/price/BOOM-1", timeout=10)
    assert r.status_code == 502
    body = r.json()
    assert body["sku"] == "BOOM-1"
    if PARTNER:
        # The broken-catalog stub answered, so the mappings are really mounted. With the
        # mount missing WireMock still starts healthy and answers 404 to everything:
        # see REGRESSION.md.
        assert body["error"] == "HTTPError"
        assert "500" in body["detail"]
    else:
        assert body["error"] == "ConnectionError"


def test_slow_partner_cannot_hang_the_shop():
    """The stub waits 5 s; the app gives up after its 2 s PARTNER_TIMEOUT and answers 502."""
    start = time.monotonic()
    r = requests.get(f"{BASE}/price/SLOW-1", timeout=10)
    elapsed = time.monotonic() - start
    assert r.status_code == 502
    assert elapsed < 4, f"took {elapsed:.1f}s: the partner timeout is not being applied"
    if PARTNER:
        assert r.json()["error"] == "ReadTimeout"


def test_visits_are_stored_in_postgres():
    """If DATABASE_URL never reached the app it would count in a file inside the container,
    and every count would vanish with it. The answer still looks fine; only `store` tells."""
    body = requests.get(f"{BASE}/visits", timeout=5).json()
    assert body["store"] == "postgres"
