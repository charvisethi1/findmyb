"""`findmyb` command-line entry point (used by the Makefile)."""

from __future__ import annotations

import asyncio
import json

import typer

from findmyb.config import get_settings
from findmyb.health import check_all

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def health() -> None:
    """Check every backing service and exit non-zero if any is down."""
    checks = asyncio.run(check_all(get_settings()))
    typer.echo(json.dumps(checks, indent=2))
    if any(v != "ok" for v in checks.values()):
        raise typer.Exit(1)


@app.command("crawl-bootstrap")
def crawl_bootstrap(area: str = typer.Option(None, help="Area name, e.g. 'Connaught Place, Delhi'")) -> None:
    """Run the resumable bootstrap crawl for an area (milestone 2)."""
    typer.echo("crawl-bootstrap is implemented in milestone 2", err=True)
    raise typer.Exit(2)


@app.command("crawl-refresh")
def crawl_refresh() -> None:
    """Run the incremental refresh and print the diff report (milestone 5)."""
    typer.echo("crawl-refresh is implemented in milestone 5", err=True)
    raise typer.Exit(2)


@app.command()
def seed() -> None:
    """Load the demo dataset (milestone 9)."""
    typer.echo("seed is implemented in milestone 9", err=True)
    raise typer.Exit(2)


if __name__ == "__main__":
    app()
