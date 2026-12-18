import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

REDEEM = "/api/v1/loyalty/redeem"
BALANCE = "/api/v1/loyalty/members/{}/balance"


def fire_together(app, member_id, source_refs, points):
    """Send one redeem request per source_ref at the same instant.
    Each request runs on its own thread with its own client and database connection."""
    barrier = threading.Barrier(len(source_refs))      # every thread waits here until all have arrived

    def attempt(source_ref):
        client = app.test_client()
        barrier.wait(timeout=10)
        resp = client.post(REDEEM, json={
            "member_id": member_id,
            "points": points,
            "source_ref": source_ref,
        })
        return resp.status_code, resp.get_json()

    with ThreadPoolExecutor(max_workers=len(source_refs)) as pool:
        return list(pool.map(attempt, source_refs))


@pytest.mark.parametrize("run", range(20))     # build plan: must pass 20 times in a row
def test_t03_concurrent_redemption(app, client, make_member, add_ledger, ledger_of, run):
    """T-03: balance 300; two requests of 200 at the same moment
    ->  one succeeds with balance 100; the other returns 409"""
    member_id = make_member()
    add_ledger(member_id, "earn", 300)

    results = fire_together(app, member_id, ["TXN-A", "TXN-B"], 200)

    assert sorted(status for status, _ in results) == [201, 409]

    winner = next(body for status, body in results if status == 201)
    loser = next(body for status, body in results if status == 409)
    assert winner["balance"] == 100
    assert loser["error"]["code"] == "insufficient_balance"

    # the database agrees: exactly one redemption was recorded
    redeems = ledger_of(member_id, "redeem")
    assert [r["points"] for r in redeems] == [-200]
    assert client.get(BALANCE.format(member_id)).get_json()["balance"] == 100


def test_ten_simultaneous_redemptions_never_overdraw(app, client, make_member, add_ledger, ledger_of):
    """Stress version: balance 1000, ten requests of 200 at once.
    Exactly 5 can succeed. The balance must end at exactly 0, never negative."""
    member_id = make_member()
    add_ledger(member_id, "earn", 1000)

    results = fire_together(app, member_id, [f"TXN-{i}" for i in range(10)], 200)

    statuses = [status for status, _ in results]
    assert statuses.count(201) == 5
    assert statuses.count(409) == 5
    assert sum(r["points"] for r in ledger_of(member_id, "redeem")) == -1000
    assert client.get(BALANCE.format(member_id)).get_json()["balance"] == 0