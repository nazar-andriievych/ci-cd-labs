# Cache — cold against warm

Two attempts of the same `publish-lab-02` run (commit `60ad7e8`, a push, so it publishes):
the first started with no lab-02 cache entries and wrote them; the second is a re-run of the
same commit, so the only difference between them is the cache.

| | run | total |
|---|---|---|
| cold | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/49837970445/attempts/1 | 75 s |
| warm | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/49837970445/attempts/2 | 52 s |

**Saved:** 23 s per run, about 31% faster. All of it came from the `image` job.

## Which cache did the work

| job | cold | warm | |
|---|---|---|---|
| `image` | 50 s | 20 s | **layer cache**: every build step logged `CACHED`, `pip install` in the `build` stage included |
| `test` | 18 s | 21 s | pip cache: `Cache restored from key: pip-Linux-py3.12-d933ac…`, but no gain |

The layer cache did the work. Without `mode=max` only the final stage would have been exported,
and the `build` stage, where `pip install` runs, would have been rebuilt every time.

The pip cache restored correctly and still saved nothing: `requirements*.txt` lists four small
packages, so downloading them costs about what restoring the cache costs, and the 3 s difference is
runner noise. It would start paying off with a heavier dependency list.

## The keys

- pip: `pip-<os>-py3.12-<hash of lab-02/requirements*.txt>`, prefix fallback `pip-<os>-py3.12-`.
  A changed requirement misses the exact key, starts from the newest entry for that Python, and
  saves a new one.
- layers: buildx keys every layer on its inputs (`type=gha`); `mode=max` keeps the `build` stage too.

Caches are scoped to the branch: lab-03 had an entry with the same pip key (identical
requirements), but a run on `lab-02` cannot read `lab-03`'s caches, so the cold run was truly cold.

## Not cached

- the published image: it is a deliverable, so it lives in GHCR, not in a cache that expires after
  7 days unused.
