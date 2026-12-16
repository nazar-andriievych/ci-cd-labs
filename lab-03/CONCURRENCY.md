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

_The runs go here once three pushes land in quick succession._
