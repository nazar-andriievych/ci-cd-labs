# Three questions for the course platform

Asked at <https://grizik.tech/obs/vmui/> for 19 December 2026, 17:20:10 UTC, right after two minutes of test traffic: 561 requests to integration, 32 of them errors on purpose, and 435 to prod with none. Every query combines both copies of an environment, because each copy counts only its own requests.

## 1. What share of requests fails, per environment?

```promql
sum by (env) (increase(app_errors_total{student="nazar-andriievych"}[5m]))
  / sum by (env) (increase(app_requests_total{student="nazar-andriievych"}[5m]))
```

```
integration  0.0566
prod         0
```

5.7% is what I sent. With `rate()` the platform answered 4.4%: it divides each series by the time that series has existed, and the one for status 500 only appeared with the first error, in the middle of the window.

## 2. How slow is the slow end, per environment?

```promql
histogram_quantile(0.95,
  sum by (le, env) (rate(app_request_seconds_bucket{student="nazar-andriievych"}[5m])))
```

```
integration  0.209
prod         0.236
```

Both answers fall in the bucket from 100 to 500 ms, so they only prove that p95 is above 100 ms. About 6% of integration's requests and 7% of prod's took longer than that.

## 3. How long has each environment been running its current containers, in seconds?

```promql
time() - min by (env) (process_start_time_seconds{student="nazar-andriievych"})
```

```
integration  714
prod         287
```

The difference, about 7 minutes, is how long this version ran on integration before prod got it: prod waits for my approval, integration does not.
