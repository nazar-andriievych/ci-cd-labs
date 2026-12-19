# Concurrency — one run per branch, and which one may be cancelled

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: false
```

- **The group** is the workflow plus the ref, so `lab-03` only ever waits for `lab-03`, and another
  workflow on the same branch never queues behind this one. A constant group would serialise the
  whole repository.
- **`cancel-in-progress: false`**: `pipeline-lab-03` only runs on `push`, and every push publishes
  to GHCR. Killing a run part-way could stop it in the middle of a push to the registry. So a running
  pipeline always finishes.
- **What does get cancelled**: a group holds one running run and at most one pending run. When a
  third push arrives, GitHub cancels the run that is still *waiting*. It never started, so it built
  nothing, published nothing and touched no cache.

## Seen on this branch

Three pushes about ten seconds apart, each changing something under `lab-03/` (the `paths:`
filter ignores empty commits):

| | run | commit | queued | ended | result | jobs run |
|---|---|---|---|---|---|---|
| A | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/49866144672 | `0bf6f49` concurrency block | 18:00:04 | 18:01:46 | success, published and promoted | 6 |
| B | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/49866192901 | `faca338` CACHE.md note | 18:00:17 | 18:00:36 | **cancelled** | **0** |
| C | https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/49866259392 | `cf3f29f` this file | 18:00:35 | 18:03:38 | success, published and promoted | 6 |

B arrived while A was running, so it waited. C arrived one second before B was cancelled: the
group can hold only one pending run, so the older one, B, went. C then waited until A finished at
18:01:46 and ran against the newest commit, which already contains B's change.

**Why cancelling B was safe:** it was cancelled while still waiting, with zero jobs started. It
built nothing, pushed nothing to GHCR, wrote no cache entry and promoted nothing. Nothing was lost
either, because C's commit includes B's.

**Where it would not have been safe:** `cancel-in-progress: true` would have cancelled A when B
arrived, possibly during `verify / image`, between pushing the layers and the manifest, or after
publishing but before `promote`. That leaves a run that published an image QA never checked. For a
pipeline that only checks things (a pull request's tests), cancelling in progress would be fine and
would save minutes.
