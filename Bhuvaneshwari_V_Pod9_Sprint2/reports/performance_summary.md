# T-08 Coupon Validation Performance Testing

## Official Target

- Request rate: 200 requests per second
- Duration: 5 minutes
- Planned requests: 60,000
- p95 latency: Below 300 ms

## Verified Smoke Test

| Metric | Result |
|---|---|
| HTTP requests | 51 |
| Successful checks | 102/102 |
| HTTP failures | 0% |
| Dropped iterations | 0 |
| p95 latency | 14.31 ms |
| Status | PASS |

## Intermediate Load Test

| Metric | Result |
|---|---|
| Target rate | 50 requests/second |
| Planned requests | 4,500 |
| Completed requests | 4,294 |
| Successful checks | 61.92% |
| HTTP failures | 38.07% |
| Dropped iterations | 206 |
| p95 latency | 9.15 seconds |
| Status | FAIL |

## Troubleshooting

- Investigated connection-refused errors.
- Replaced the Flask development server with Waitress.
- Identified Waitress connection-limit exhaustion.
- Configured connection limits and inactive channel cleanup.
- Reviewed coupon validation database queries.
- Executed controlled load tests.

## Final Acceptance Status

T-08 is implemented but has not met the full
performance acceptance criteria in the tested
local Windows environment.

Further performance optimisation is required.