"""Automated latency acceptance test T-08 (200 RPS, p95 < 300 ms)."""

from __future__ import annotations

from scripts.load_test_t08 import run_t08_benchmark


def test_acceptance_t08_validation_latency_under_200_rps(tmp_path):
    """T-08: Sustain 200 RPS against /api/v1/coupons/validate and assert p95 < 300 ms."""
    db_file = tmp_path / "t08_load.db"
    report_file = tmp_path / "t08_report.json"

    summary = run_t08_benchmark(
        rps=200,
        duration_seconds=2,
        db_uri=f"sqlite:///{db_file.as_posix()}",
        workers=24,
        report_path=str(report_file),
    )

    assert summary["total_requests"] == 400
    assert summary["error_count"] == 0
    assert summary["p95_ms"] < 300.0
    assert summary["passed"] is True
