# Cache — cold against warm

Two runs of `pipeline-lab-03`, same requirements, same Dockerfile. The cold run started
with both caches empty and wrote them; the warm run read them back.

| | run | total |
|---|---|---|
| cold | COLD_URL | COLD_TIME |
| warm | WARM_URL | WARM_TIME |

**Saved:** SAVING per run.

## What did the work

- **Layer cache** (`cache-from` / `cache-to: type=gha,mode=max`) — WHICH_STEPS
- **Dependency cache** (`actions/cache` on `~/.cache/pip`) — PIP_NOTE

## The keys

- pip: `pip-<os>-py<version>-<hash of lab-03/requirements*.txt>`, prefix fallback
  `pip-<os>-py<version>-`. One entry per Python version, so the two matrix rows never fight
  over one key.
- layers: buildx keys every layer on its inputs; `mode=max` keeps the `build` stage too,
  where `apt-get` and `pip install` run.

## Not cached

- the Postgres and WireMock images the QA stage pulls — they are someone else's images,
  pulled fresh by tag from their registry.
- the published image itself — it is a deliverable, so it lives in GHCR, never in a cache.
