from datetime import datetime, timezone, timedelta

import click

from flask.cli import with_appcontext

from sqlalchemy import select, func, and_, update

from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.tiers import (
    calculate_tier,
    tier_window_start
)


IST = timezone(timedelta(hours=5, minutes=30))


def recalculate_tiers(as_of=None):

    if as_of is None:

        as_of = datetime.now(IST).replace(
            tzinfo=None
        )

    start_date = tier_window_start(as_of)

    scanned = 0

    updated = 0

    # Start transaction
    with db.session.begin():

        # Calculate points earned by each member
        rows = db.session.execute(

            select(
                Member.member_id,
                Member.tier,

                func.coalesce(
                    func.sum(PointsLedger.points),
                    0
                ).label("total_earned")
            )

            .outerjoin(
                PointsLedger,

                and_(
                    Member.member_id == PointsLedger.member_id,

                    PointsLedger.entry_type == "earn",

                    PointsLedger.created_at >= start_date,

                    PointsLedger.created_at <= as_of
                )
            )

            .group_by(
                Member.member_id,
                Member.tier
            )

        ).all()

        for member_id, current_tier, total_earned in rows:

            scanned += 1

            new_tier = calculate_tier(
                int(total_earned)
            )

            # Update only if the tier has changed
            if current_tier != new_tier:

                db.session.execute(

                    update(Member)

                    .where(
                        Member.member_id == member_id
                    )

                    .values(
                        tier=new_tier
                    )
                )

                updated += 1

    return {
        "members_scanned": scanned,
        "tiers_updated": updated
    }


@click.command("recalculate-tiers")
@with_appcontext
def recalculate_tiers_command():

    result = recalculate_tiers()

    click.echo(
        "Membership tier recalculation completed"
    )

    click.echo(
        f"Members scanned: {result['members_scanned']}"
    )

    click.echo(
        f"Tiers updated: {result['tiers_updated']}"
    )