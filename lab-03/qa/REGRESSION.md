# Regression: the partner that was up and empty

## What happened

In lab 1, adding the WireMock partner to `compose.yaml`, I wrote the stub mount as

```yaml
volumes:
  - ./partner/mappings
```

with no target path. Compose reads a single path as the *container* side, so WireMock would have
started with an empty anonymous volume instead of the stubs. The container is healthy and answers
every request, with a 404, so `/price` returns 502 for every SKU while nothing looks down. It was
caught in review before it ran: a near-miss rather than an outage, but nothing automated would have
caught it.

## The case it left behind

`test_broken_partner_surfaces_as_502` in `test_partner.py`. With the partner up it asserts that
`/price/BOOM-1` fails with the partner's **500**, which only `catalog-broken.json` produces.
With the mappings missing, the same request fails with a **404**, and the case goes red. A plain
"is `/price` a 502" check could not tell those two apart.

## Proven against the incident

The same stack with the mount removed (`volumes: !reset []` on `partner`). All three containers
report healthy, and the suite goes red with the cause in the message:

```
partner Up 10 seconds (healthy)
E   AssertionError: assert '500' in '404 Client Error: Not Found for url: http://partner:8080/v1/catalog/BOOM-1'
FAILED qa/test_partner.py::test_broken_partner_surfaces_as_502
FAILED qa/test_partner.py::test_slow_partner_cannot_hang_the_shop
FAILED qa/test_smoke.py::test_price_depends_on_the_partner - assert 502 == 200
3 failed, 5 passed in 0.66s
```

With the mount back, the same `partner` row: `8 passed`.

## The check to require

Branch protection would require **`qa / qa (partner)`**: only the matrix row with the partner up can
see this. The `none` row checks the opposite (a missing partner answers 502 with `ConnectionError`).
That check name comes from the job and matrix names, so renaming either one silently drops the
requirement.
