import math
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

VALIDATE = "/api/v1/coupons/validate"
RATE = 200                                              # requests per second
SECONDS = int(os.environ.get("T08_SECONDS", "10"))      # the spec says 300; k6 does the full run


@pytest.mark.load
def test_t08_validation_p95_under_300ms(app, make_member, make_campaign, make_coupon):
    """T-08: 200 requests per second  ->  95th percentile validation time under 300 ms"""
    member_id = make_member()
    code = make_coupon(make_campaign(), max_total_uses=10 ** 9)
    body = {
        "code": code,
        "member_id": member_id,
        "basket_total_inr": 1000,
        "items": [{"sku_id": "SKU-1", "qty": 2, "unit_price": 500}],
        "other_coupons": [],
    }

    def one_call(_):
        client = app.test_client()
        started = time.perf_counter()
        resp = client.post(VALIDATE, json=body)
        return resp.status_code, (time.perf_counter() - started) * 1000     # milliseconds

    futures = []
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=32) as pool:
        for i in range(RATE * SECONDS):                 # send on a fixed schedule, 200 per second
            wait = start + i / RATE - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
            futures.append(pool.submit(one_call, i))
        results = [f.result() for f in futures]

    latencies = sorted(ms for _, ms in results)
    p95 = latencies[math.ceil(0.95 * len(latencies)) - 1]
    print(f"\nT-08: {len(latencies)} requests, p50={latencies[len(latencies) // 2]:.1f} ms, "
          f"p95={p95:.1f} ms, max={latencies[-1]:.1f} ms")

    assert all(status == 200 for status, _ in results)
    assert p95 < 300