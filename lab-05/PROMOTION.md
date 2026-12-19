# What was promoted

One image, built once and deployed to both environments by digest:

```
ghcr.io/nazar-andriievych/ci-cd-labs@sha256:ec3ac7d29b18d01532c517efafd8196d4e328875ea345807c895f89b1baa8b8c
```

Built from commit `897210f`. The run that built and deployed it: <https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/50492456843>

| | integration | prod |
|---|---|---|
| deployed, 19 December 2026 (UTC) | 13:23:45 | 13:53:14 |
| URL | <https://grizik.tech/nazar-andriievych/integration/cats> | <https://grizik.tech/nazar-andriievych/prod/cats> |
| deployment | [job](https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/50492456843/job/155798308729) · [history](https://github.com/nazar-andriievych/ci-cd-labs/deployments/integration) | [job](https://github.com/nazar-andriievych/ci-cd-labs/actions/runs/50492456843/job/155806872699) · [history](https://github.com/nazar-andriievych/ci-cd-labs/deployments/prod) |
| `/ready` configuration hash | `977f9cab50709518` | `d123a5ced7cd3136` |

The `resolve` job decides the digest, and both deploy jobs receive it from there. Neither builds an image nor pulls one by tag.

Prod's first two attempts failed before Terraform started, because the runner could not reach the server. Only the `prod` job was run again, so the digest did not change.
