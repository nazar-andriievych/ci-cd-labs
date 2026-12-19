# Three questions for the course platform

Asked at <https://grizik.tech/obs/vmui/>. Every query sums over `copy`, because each environment has two copies and each one counts only its own requests.

## 1. What share of requests fails, per environment?

```promql
sum by (env) (rate(app_errors_total{student="nazar-andriievych"}[5m]))
  / sum by (env) (rate(app_requests_total{student="nazar-andriievych"}[5m]))
```

Answer: added after the deployment.

## 2. How slow is the slow end, per environment?

```promql
histogram_quantile(0.95,
  sum by (le, env) (rate(app_request_seconds_bucket{student="nazar-andriievych"}[5m])))
```

Answer: added after the deployment.

## 3. How long has each environment been running its current containers, in seconds?

```promql
time() - min by (env) (process_start_time_seconds{student="nazar-andriievych"})
```

`prod` waits for my approval and `integration` does not, so `integration` should always be older.

Answer: added after the deployment.
