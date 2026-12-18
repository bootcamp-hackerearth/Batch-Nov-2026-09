from datetime import datetime, timezone, timedelta
from uuid import uuid4

import click

from flask.cli import with_appcontext

from sqlalchemy import select

from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.expiry import get_expiry_candidates


IST = timezone(timedelta(hours=5, minutes=30))


def run_expiry_job(as_of=None, member_id=None):

    if as_of is None:
        as_of = datetime.now(IST).date()

    members_scanned = 0
    expiry_entries_created = 0
    expired_points = 0

    # Identify members with expired earning entries
    with db.session.begin():

        query = (

            select(PointsLedger.member_id)

            .where(
                PointsLedger.entry_type == "earn",
                PointsLedger.expires_at < as_of,
                PointsLedger.points > 0
            )

            .distinct()

            .order_by(PointsLedger.member_id)
        )

        if member_id is not None:

            query = query.where(
                PointsLedger.member_id == member_id
            )

        member_ids = db.session.execute(
            query
        ).scalars().all()

    # Process each member
    for current_member_id in member_ids:

        member_expired_points = 0
        member_entries_created = 0

        with db.session.begin():

            # Lock the member row
            member = db.session.execute(

                select(Member)

                .where(
                    Member.member_id == current_member_id
                )

                .with_for_update()

            ).scalar_one_or_none()

            if member is None:
                continue

            # Retrieve ledger history
            entries = db.session.execute(

                select(PointsLedger)

                .where(
                    PointsLedger.member_id == current_member_id
                )

            ).scalars().all()

            # Identify remaining expired points
            candidates = get_expiry_candidates(
                entries,
                as_of
            )

            # Record expiry entries
            for candidate in candidates:

                expiry_entry = PointsLedger(

                    entry_id=str(uuid4()),

                    member_id=current_member_id,

                    entry_type="expire",

                    points=candidate["points"],

                    source_ref=candidate["source_ref"],

                    campaign_id=candidate["campaign_id"],

                    expires_at=None
                )

                db.session.add(expiry_entry)

                member_entries_created += 1

                member_expired_points += abs(
                    candidate["points"]
                )

            db.session.flush()

        members_scanned += 1

        expiry_entries_created += member_entries_created

        expired_points += member_expired_points

    return {

        "members_scanned": members_scanned,

        "expiry_entries_created": expiry_entries_created,

        "expired_points": expired_points
    }


# Register Flask CLI command
@click.command("run-expiry")
@with_appcontext
def run_expiry_command():

    result = run_expiry_job()

    click.echo("Points expiry job completed")

    click.echo(
        f"Members scanned: {result['members_scanned']}"
    )

    click.echo(
        f"Expiry entries created: "
        f"{result['expiry_entries_created']}"
    )

    click.echo(
        f"Expired points: {result['expired_points']}"
    )