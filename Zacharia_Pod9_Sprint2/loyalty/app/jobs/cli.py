"""Flask CLI commands for scheduled nightly jobs (F-03, F-07)."""

from __future__ import annotations

from datetime import date

import click
from flask import Flask

from app.domain.expiry import expire_points
from app.domain.tiers import recalculate_tiers


def register_job_commands(app: Flask) -> None:
    """Register `flask jobs ...` CLI commands on the Flask application."""

    @app.cli.group("jobs")
    def jobs_group():
        """Run loyalty batch jobs (expiry & tier recalculation)."""

    @jobs_group.command("expire-points")
    @click.option("--as-of", "as_of_str", default=None, help="ISO date YYYY-MM-DD (default today).")
    def cli_expire_points(as_of_str: str | None) -> None:
        """Daily 00:30 IST expiry job (F-07)."""
        as_of = date.fromisoformat(as_of_str) if as_of_str else None
        result = expire_points(as_of_date=as_of)
        click.echo(
            f"Expiry complete ({result.as_of_date}): "
            f"entries={result.expired_entries_created}, points={result.total_points_expired}"
        )

    @jobs_group.command("recalculate-tiers")
    @click.option("--as-of", "as_of_str", default=None, help="ISO date YYYY-MM-DD (default today).")
    def cli_recalculate_tiers(as_of_str: str | None) -> None:
        """Daily 01:00 IST tier recalculation job (F-03)."""
        as_of = date.fromisoformat(as_of_str) if as_of_str else None
        result = recalculate_tiers(as_of_date=as_of)
        click.echo(
            f"Tiers complete ({result.as_of_date}): "
            f"evaluated={result.members_evaluated}, updated={result.members_updated}"
        )
