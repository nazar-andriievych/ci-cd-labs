# Cache — cold against warm

Two runs of `pipeline-lab-03`, same requirements, same Dockerfile. The cold run started
with both caches empty and wrote them; the warm run read them back.

| | run | total |
|---|---|---|
| cold | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/46967864459 | 126 s |
| warm | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/46968356494 | 100 s |

**Saved:** 26 s per run, about 21% faster.

> **Measured before the review fix.** These runs still had `RUN apt-get … build-essential libpq-dev`
> in the build stage, which is why `apt-get` appears below. It was removed after review (`d929c10`):
> every dependency installs from a wheel, so nothing compiles. The cold build lost that step entirely;
> the warm one never ran it anyway, because it was a cached layer.

## Which cache did the work

| job | cold | warm | |
|---|---|---|---|
| `verify / image` | 60 s | 32 s | **layer cache** — every step of both stages logged `CACHED`, `apt-get` and `pip install` included |
| `verify / test (3.12)` | 16 s | 11 s | pip cache — packages restored instead of downloaded |
| `verify / test (3.11)` | 9 s | 8 s | pip cache — three small packages, little to save |
| `qa / qa` | 34 s | 39 s | nothing cached here; pulls and starts the stack every run |

The layer cache did almost all of the work: the warm build log shows `#9 [build 2/5] RUN apt-get …
CACHED` and `#13 [build 5/5] RUN pip … install … CACHED`. Without `mode=max` the `build` stage
would not have been exported, and those two steps would have run again. The dependency cache saves a few seconds,
because `requirements.txt` is three packages. The saving is held down by the QA stage, which
costs the same on both runs.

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
