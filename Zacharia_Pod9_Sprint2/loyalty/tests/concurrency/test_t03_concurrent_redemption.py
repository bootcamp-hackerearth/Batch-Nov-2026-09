"""Concurrency acceptance test T-03 (TDD Section 17 & Section 18 Step 3: pass 20 times in a row)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app import create_app
from app.extensions import db


def test_acceptance_t03_concurrent_redemption_20_runs(tmp_path):
    """T-03: Balance 300; two simultaneous requests of 200 -> one 201 (balance=100), one 409."""
    db_file = tmp_path / "t03_concurrency.db"
    app = create_app(
        "testing",
        config_overrides={
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"timeout": 30}},
        },
    )

    with app.app_context():
        db.create_all()

    try:
        setup_client = app.test_client()
        for iteration in range(20):
            member_id = setup_client.post(
                "/api/v1/loyalty/members",
                json={"mobile": f"+91950000{iteration:04d}"},
            ).get_json()["member_id"]

            earn_res = setup_client.post(
                "/api/v1/loyalty/earn",
                json={
                    "member_id": member_id,
                    "source_ref": f"T03-EARN-{iteration}",
                    "net_amount_inr": 30000,
                },
            )
            assert earn_res.status_code == 201
            assert earn_res.get_json()["balance"] == 300

            barrier = Barrier(2)

            def _redeem_worker(worker_idx: int) -> tuple[int, dict]:
                thread_client = app.test_client()
                barrier.wait()
                res = thread_client.post(
                    "/api/v1/loyalty/redeem",
                    json={
                        "member_id": member_id,
                        "points": 200,
                        "source_ref": f"T03-RED-{iteration}-{worker_idx}",
                    },
                )
                return res.status_code, res.get_json()

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(_redeem_worker, [1, 2]))

            statuses = sorted(status for status, _ in outcomes)
            assert statuses == [201, 409], f"Iteration {iteration} failed: {outcomes}"

            winner_payload = next(body for status, body in outcomes if status == 201)
            assert winner_payload == {"inr_value": 50.0, "balance": 100}

            final_bal = setup_client.get(
                f"/api/v1/loyalty/members/{member_id}/balance"
            ).get_json()["balance"]
            assert final_bal == 100
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
