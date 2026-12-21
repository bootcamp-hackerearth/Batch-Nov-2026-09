"""Load test runner for T-08: 200 RPS coupon validation p95 < 300 ms (TDD Section 17/18)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import http.client
import json
import logging
import math
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from werkzeug.serving import make_server

from app import create_app
from app.extensions import db


def percentile(sorted_values: list[float], pct: float) -> float:
    """Compute nearest-rank percentile from a sorted non-empty list."""
    if not sorted_values:
        return 0.0
    idx = max(0, min(len(sorted_values) - 1, math.ceil((pct / 100.0) * len(sorted_values)) - 1))
    return sorted_values[idx]


def run_t08_benchmark(
    *,
    rps: int = 200,
    duration_seconds: int = 300,
    db_uri: str | None = None,
    workers: int = 24,
    report_path: str | None = "reports/t08_latency_report.json",
) -> dict:
    """Start a threaded Flask server, sustain `rps` requests/s to /coupons/validate, and measure p95."""
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    if db_uri is None:
        default_db = Path(__file__).resolve().parent.parent / "instance" / "t08_load.db"
        default_db.parent.mkdir(parents=True, exist_ok=True)
        db_uri = f"sqlite:///{default_db.as_posix()}"
    elif db_uri.startswith("sqlite:///") and ":memory:" not in db_uri:
        rel_path = db_uri.replace("sqlite:///", "", 1)
        Path(rel_path).parent.mkdir(parents=True, exist_ok=True)

    app = create_app(
        "testing",
        config_overrides={
            "SQLALCHEMY_DATABASE_URI": db_uri,
            "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"timeout": 30}}
            if db_uri.startswith("sqlite")
            else {"pool_size": 20, "max_overflow": 20, "pool_pre_ping": True},
        },
    )

    with app.app_context():
        db.drop_all()
        db.create_all()

    seed_client = app.test_client()
    today = date.today()
    seed_client.post(
        "/api/v1/campaigns",
        json={
            "campaign_id": "CAMP-LOAD-T08",
            "budget_inr": 500000,
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    seed_client.post(
        "/api/v1/coupons",
        json={
            "code": "LOAD20",
            "type": "percent_off",
            "value": 20,
            "valid_from": today.isoformat(),
            "valid_to": (today + timedelta(days=30)).isoformat(),
            "max_total_uses": 1000000,
            "per_customer_limit": 1000000,
            "stackable": False,
            "campaign_id": "CAMP-LOAD-T08",
        },
    )
    member_id = seed_client.post(
        "/api/v1/loyalty/members",
        json={"mobile": "+919000000888"},
    ).get_json()["member_id"]

    server = make_server("127.0.0.1", 0, app, threaded=True)
    port = server.server_port
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    payload_bytes = json.dumps(
        {
            "code": "LOAD20",
            "member_id": member_id,
            "basket_total_inr": 1500,
            "items": [{"sku_id": "SKU-1", "qty": 2, "unit_price": 750}],
            "other_coupons": [],
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json", "Content-Length": str(len(payload_bytes))}

    thread_local = threading.local()

    def _send_one(_idx: int) -> tuple[int, float]:
        conn = getattr(thread_local, "conn", None)
        if conn is None:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            thread_local.conn = conn
        t0 = time.perf_counter()
        try:
            conn.request("POST", "/api/v1/coupons/validate", body=payload_bytes, headers=headers)
            resp = conn.getresponse()
            resp.read()
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return resp.status, elapsed_ms
        except Exception:
            conn.close()
            thread_local.conn = None
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return 599, elapsed_ms

    total_requests = rps * duration_seconds
    latencies_ms: list[float] = []
    errors = 0
    start_wall = time.perf_counter()

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = []
            interval = 1.0 / rps
            for i in range(total_requests):
                target_time = start_wall + (i * interval)
                now = time.perf_counter()
                if target_time > now:
                    time.sleep(target_time - now)
                futures.append(pool.submit(_send_one, i))

            for fut in futures:
                status, ms = fut.result()
                latencies_ms.append(ms)
                if status != 200:
                    errors += 1
    finally:
        total_elapsed = time.perf_counter() - start_wall
        server.shutdown()
        server.server_close()
        with app.app_context():
            db.session.remove()
            db.engine.dispose()

    latencies_ms.sort()
    summary = {
        "target_rps": rps,
        "duration_seconds": duration_seconds,
        "total_requests": len(latencies_ms),
        "achieved_rps": round(len(latencies_ms) / max(total_elapsed, 0.001), 2),
        "error_count": errors,
        "min_ms": round(latencies_ms[0], 2) if latencies_ms else 0.0,
        "avg_ms": round(sum(latencies_ms) / len(latencies_ms), 2) if latencies_ms else 0.0,
        "p50_ms": round(percentile(latencies_ms, 50), 2),
        "p95_ms": round(percentile(latencies_ms, 95), 2),
        "p99_ms": round(percentile(latencies_ms, 99), 2),
        "max_ms": round(latencies_ms[-1], 2) if latencies_ms else 0.0,
        "sla_target_p95_ms": 300.0,
        "passed": errors == 0 and percentile(latencies_ms, 95) < 300.0,
    }

    if report_path:
        out = Path(report_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run T-08 200 RPS coupon validation load test.")
    parser.add_argument("--rps", type=int, default=200, help="Target requests per second.")
    parser.add_argument(
        "--duration",
        type=int,
        default=300,
        help="Test duration in seconds (default 300s = 5 minutes per TDD T-08).",
    )
    parser.add_argument("--report", default="reports/t08_latency_report.json")
    args = parser.parse_args()

    result = run_t08_benchmark(rps=args.rps, duration_seconds=args.duration, report_path=args.report)
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
