"""
Marsik's spaceship shop, now with more than one of it.

Lab 4 ran this somewhere. Lab 5 runs it TWICE, in two environments, from one
image, and the only difference between the two is what the environment handed
it. So this file's job is to make that difference visible:

    /health    nothing            is the process alive
    /ready     THE CONFIGURATION  a hash of what this copy was started with
    /whoami    WHICH COPY         the hostname answering
    /version   WHICH BYTES        the digest this image was deployed as
    /visits    OUR state          a counter, in this environment's own database
    /cats      the shop           the catalogue, with this environment's greeting
    /metrics   THE NUMBERS        requests, errors and latency of this one copy

Nothing here reads a file to decide how to behave and nothing here knows the
name of a machine. Everything comes from the environment, which is the whole
reason one image can be two environments.

Lab 6 added the metrics and the JSON log lines. The metric names and the request
id handling come from catshop-examples/observability/app.py.
"""
import hashlib
import json
import logging
import os
import socket
import sys
import time
import uuid
from pathlib import Path

from flask import Flask, g, has_request_context, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    ProcessCollector,
    disable_created_metrics,
    generate_latest,
)
from werkzeug.serving import make_server

app = Flask(__name__)

# ── what the environment decides ─────────────────────────────────────────────
# The name of the environment. Deliberately NOT part of the configuration hash
# below: a name is not a configuration. Two environments that differ only by
# their name are one environment wearing two labels, and the hash is what says
# so.
APP_ENV = os.environ.get("APP_ENV", "local")

# Three ordinary settings. These are the kind of thing an environment VARIABLE
# holds: not secret, and different per environment on purpose.
LOG_LEVEL = os.environ.get("LOG_LEVEL", "info")
CAT_GREETING = os.environ.get("CAT_GREETING", "meow")
CATS_PER_PAGE = int(os.environ.get("CATS_PER_PAGE", "3"))

# Two credentials. These are the kind of thing an environment SECRET holds, and
# neither is ever printed: what is printed is a fingerprint, which is enough to
# prove two environments hold different values and useless to anyone who reads
# it.
APP_SECRET = os.environ.get("APP_SECRET", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# Baked in at build time (--build-arg), not set at run time. A version that can
# be changed without rebuilding is not telling you which code is running.
GIT_SHA = os.environ.get("GIT_SHA", "unknown")
# Set by the deployment, because the image cannot know its own digest: the
# digest is of the image, so it exists only after the build finished.
IMAGE_DIGEST = os.environ.get("IMAGE_DIGEST", "unknown")

DB_RETRIES = int(os.environ.get("DB_RETRIES", "30"))
COUNTER_FILE = Path(os.environ.get("COUNTER_FILE", "/tmp/visits.txt"))

CATALOGUE = [
    {"sku": "cat-001", "name": "Marsik", "price": 42.0},
    {"sku": "cat-002", "name": "Sirko", "price": 37.5},
    {"sku": "cat-003", "name": "Barsik", "price": 55.0},
    {"sku": "cat-004", "name": "Murchyk", "price": 29.0},
    {"sku": "cat-005", "name": "Lapka", "price": 61.0},
]


def fingerprint(value):
    """A value you can compare and cannot read back.

    sha256 of the value, first twelve hex characters, and an empty value is
    reported as empty rather than as the hash of nothing — otherwise every
    environment that forgot the secret would agree with every other one.
    """
    if not value:
        return "unset"
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def config_hash():
    """What this copy was configured with, as one comparable number.

    The point of this function is the SET it hashes. APP_ENV is not in it, and
    neither is anything the machine decided — the hostname, the port, the
    container id. What is in it is exactly what an environment supplied, with
    secrets entering as fingerprints so this can be served to anybody.

    Two environments with the same hash were configured identically, whatever
    their names say.
    """
    material = {
        "log_level": LOG_LEVEL,
        "cat_greeting": CAT_GREETING,
        "cats_per_page": CATS_PER_PAGE,
        "app_secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
    }
    blob = json.dumps(material, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ── logs ─────────────────────────────────────────────────────────────────────
class JSONFormatter(logging.Formatter):
    """One JSON object per line. Inside a request, the request id is always on it."""

    def format(self, record):
        line = {
            "ts": round(record.created, 3),
            "level": record.levelname.lower(),
            "msg": record.getMessage(),
            "env": APP_ENV,
        }
        if has_request_context():
            line["request_id"] = g.get("request_id")
        line.update(getattr(record, "fields", {}))
        if record.exc_info:
            # json.dumps escapes the newlines, so a traceback is still one line
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line)


# On the root logger, so Flask's and werkzeug's own lines come out as JSON too.
_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(JSONFormatter())
logging.basicConfig(
    level={"debug": logging.DEBUG, "warn": logging.WARNING, "error": logging.ERROR}.get(
        LOG_LEVEL, logging.INFO
    ),
    handlers=[_handler],
)
# werkzeug's access line would repeat "request finished" without the id
logging.getLogger("werkzeug").setLevel(logging.ERROR)


def log(level, msg, **fields):
    logging.getLogger("catshop").log(level, msg, extra={"fields": fields})


# ── metrics ──────────────────────────────────────────────────────────────────
# Our own registry: the default one adds series about Python's garbage collector.
# *_created would be one more series per label set, and nothing here reads it.
disable_created_metrics()
REGISTRY = CollectorRegistry()
ProcessCollector(registry=REGISTRY)  # start time, memory, CPU of this copy

# Every label value below comes from a fixed list: our routes and HTTP's statuses.
REQUESTS = Counter(
    "app_requests_total", "Requests served.", ["route", "status"], registry=REGISTRY
)
ERRORS = Counter("app_errors_total", "Requests answered with a 5xx.", registry=REGISTRY)
LATENCY = Histogram(
    "app_request_seconds",
    "Request latency.",
    ["route"],
    # Measured: routes without the database take about 1 ms, routes with it take
    # 11-19 ms, or around 40 ms under load. So the narrow buckets are there:
    # p95 is only as exact as the bucket it lands in.
    buckets=[0.001, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.1, 0.5],
    registry=REGISTRY,
)

# Asked on a timer by machines. Counting them would drown the real traffic.
NOT_TRAFFIC = {"/health", "/metrics"}


@app.before_request
def start_request():
    # The caller's id when there is one, so one id follows the request everywhere.
    g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
    g.started = time.perf_counter()
    if request.path not in NOT_TRAFFIC:
        log(logging.INFO, "request started", method=request.method, path=request.path)


@app.after_request
def finish_request(response):
    """Runs for 404s and crashes too: Flask turns both into a response first."""
    response.headers["X-Request-ID"] = g.request_id
    if request.path in NOT_TRAFFIC:
        return response
    seconds = time.perf_counter() - g.started
    # The route, never the path: a stranger can invent paths without end.
    route = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(route=route, status=response.status_code).inc()
    LATENCY.labels(route=route).observe(seconds)
    failed = response.status_code >= 500
    if failed:
        ERRORS.inc()
    log(
        logging.ERROR if failed else logging.INFO,
        "request finished",
        route=route,
        status=response.status_code,
        seconds=round(seconds, 5),
    )
    return response


# ── storage ──────────────────────────────────────────────────────────────────
def _db():
    import psycopg

    return psycopg.connect(DATABASE_URL, connect_timeout=3)


def init_db():
    """The database is a separate container and starts at its own pace."""
    for attempt in range(1, DB_RETRIES + 1):
        try:
            with _db() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS visits ("
                    "  id serial PRIMARY KEY, at timestamptz DEFAULT now())"
                )
            log(logging.INFO, "db ready", attempt=attempt)
            return True
        except Exception as exc:  # noqa: BLE001 — any driver error means "not yet"
            log(logging.WARNING, "db not ready", attempt=attempt, of=DB_RETRIES, reason=str(exc))
            time.sleep(1)
    log(logging.ERROR, "giving up on the database, /visits will answer 503")
    return False


def bump_db():
    with _db() as conn:
        conn.execute("INSERT INTO visits DEFAULT VALUES")
        return conn.execute("SELECT count(*) FROM visits").fetchone()[0]


def bump_file():
    COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
    n = int(COUNTER_FILE.read_text().strip() or 0) if COUNTER_FILE.exists() else 0
    n += 1
    COUNTER_FILE.write_text(str(n))
    return n


# ── routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    """Liveness. Says nothing about the database, on purpose."""
    return "ok\n"


@app.get("/metrics")
def metrics():
    """This copy's numbers only. The other copy counts in its own memory."""
    return generate_latest(REGISTRY), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/ready")
def ready():
    """Readiness, and the evidence that this environment is its own environment.

    `config` is the hash; `secret` and `database` are fingerprints. Nothing here
    is a secret, and all of it is comparable between two running copies.
    """
    body = {
        "env": APP_ENV,
        "config": config_hash(),
        "greeting": CAT_GREETING,
        "log_level": LOG_LEVEL,
        "cats_per_page": CATS_PER_PAGE,
        "secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
        "store": "postgres" if DATABASE_URL else "file",
    }
    try:
        if DATABASE_URL:
            with _db() as conn:
                conn.execute("SELECT 1")
        return jsonify(ready=True, **body)
    except Exception as exc:  # noqa: BLE001
        return jsonify(ready=False, error=str(exc)[:200], **body), 503


@app.get("/whoami")
def whoami():
    """Which copy answered. With one replica this is noise; with two it is the lesson."""
    return jsonify(
        host=socket.gethostname(),
        env=APP_ENV,
        instance=os.environ.get("INSTANCE_ID", socket.gethostname()),
        forwarded_for=request.headers.get("X-Forwarded-For"),
        request_id=g.request_id,
    )


@app.get("/version")
def version():
    """Which bytes are running. The promotion check reads this."""
    return jsonify(sha=GIT_SHA, digest=IMAGE_DIGEST, env=APP_ENV)


@app.get("/visits")
def visits():
    """This environment's own state, in this environment's own database."""
    try:
        n = bump_db() if DATABASE_URL else bump_file()
        return jsonify(visits=n, store="postgres" if DATABASE_URL else "file", env=APP_ENV)
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc)[:200], store="postgres" if DATABASE_URL else "file"), 503


@app.get("/cats")
def cats():
    """The shop. Paged by a number the environment chose."""
    page = max(1, int(request.args.get("page", "1")))
    start = (page - 1) * CATS_PER_PAGE
    return jsonify(
        greeting=CAT_GREETING,
        env=APP_ENV,
        page=page,
        per_page=CATS_PER_PAGE,
        total=len(CATALOGUE),
        cats=CATALOGUE[start : start + CATS_PER_PAGE],
    )


if __name__ == "__main__":
    if DATABASE_URL:
        init_db()
    port = int(os.environ.get("PORT", "8080"))
    log(
        logging.INFO,
        "catshop up",
        port=port,
        config=config_hash(),
        store="postgres" if DATABASE_URL else "file",
    )
    # Threaded, single process: one process is why a counter in memory is a
    # counter. make_server and not app.run, which prints a plain-text banner.
    make_server("0.0.0.0", port, app, threaded=True).serve_forever()
