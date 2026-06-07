"""Loaded Plate Ops — CLI entry point."""

from __future__ import annotations

import sys

import click
from rich.console import Console

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.database import init_db, get_db
from loaded_plate_ops.app.utils.logging import configure_root_logger

console = Console()


@click.group()
@click.option("--env-file", default=".env", help="Path to .env file")
def cli(env_file: str) -> None:
    """The Loaded Plate Ops — meal prep operations system."""
    settings = get_settings()
    configure_root_logger(settings.log_level)
    if settings.safe_mode:
        console.print("[bold yellow]⚠  SAFE MODE ON[/] — external writes are blocked.")
    if settings.dry_run:
        console.print("[bold cyan]ℹ  DRY RUN ON[/] — API calls will be simulated.")


@cli.command()
def setup() -> None:
    """Initialize the database and seed demo data."""
    from loaded_plate_ops.app.db.seed import seed_demo_data

    console.print("Creating database tables...")
    init_db()
    console.print("[green]✓ Tables created[/]")

    with get_db() as session:
        seed_demo_data(session)
    console.print("[green]✓ Demo data seeded[/]")
    console.print("\nRun [bold]streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py[/] to start the dashboard.")


@cli.command()
def status() -> None:
    """Show current configuration and integration status."""
    settings = get_settings()
    console.print(f"\n[bold]{settings.business_name}[/] — Loaded Plate Ops\n")
    console.print(f"  Safe mode:        {'[green]ON[/]' if settings.safe_mode else '[red]OFF[/]'}")
    console.print(f"  Dry run:          {'[green]ON[/]' if settings.dry_run else '[yellow]OFF[/]'}")
    console.print(f"  Database:         {settings.database_url}")
    console.print(f"  Google creds:     {'[green]configured[/]' if settings.google_credentials_configured else '[yellow]not configured[/]'}")
    console.print(f"  Linear:           {'[green]configured[/]' if settings.linear_configured else '[yellow]not configured[/]'}")
    console.print(f"  Routing:          {settings.routing_provider} ({'[green]configured[/]' if settings.routing_configured else '[yellow]not configured[/]'})")
    console.print(f"  IRS mileage rate: ${settings.irs_mileage_rate}/mile")
    console.print(f"  Target margin:    {settings.target_margin:.0%}")


@cli.command()
def import_orders() -> None:
    """Import new orders from Google Sheets (or demo CSV in dry-run mode)."""
    from loaded_plate_ops.app.sheets_client import SheetsClient
    from loaded_plate_ops.app.parsers.order_parser import parse_order_row
    from loaded_plate_ops.app.services.order_service import import_order_from_dict

    settings = get_settings()
    client = SheetsClient(settings)
    rows = client.get_order_rows(dry_run=settings.dry_run)
    console.print(f"Found {len(rows)} order row(s)")

    with get_db() as session:
        imported = 0
        for row in rows:
            try:
                parsed = parse_order_row(row)
                order = import_order_from_dict(session, parsed)
                imported += 1
                console.print(f"  [green]✓[/] Order {order.order_id} — {parsed.get('customer_name', '?')}")
            except Exception as exc:
                console.print(f"  [red]✗[/] Row error: {exc}")

    console.print(f"\n[green]{imported} order(s) imported.[/]")


@cli.command()
def backup() -> None:
    """Create a database backup."""
    from loaded_plate_ops.app.services.backup_service import create_backup

    with get_db() as session:
        b = create_backup(session, backup_type="manual", created_by="cli")
        console.print(f"[green]✓ Backup created:[/] {b.backup_file_path} ({b.file_size or 0:,} bytes)")


@cli.command()
@click.argument("week_start", required=False)
def generate_plan(week_start: str | None) -> None:
    """Generate cook plan and assembly plan for the week."""
    from loaded_plate_ops.app.utils.dates import week_start as current_week, parse_date
    from loaded_plate_ops.app.services.cook_plan_service import generate_cook_plan
    from loaded_plate_ops.app.services.assembly_plan_service import generate_assembly_plan
    from datetime import date

    d = parse_date(week_start) if week_start else current_week()
    console.print(f"Generating plan for week of {d}...")

    with get_db() as session:
        cook_tasks = generate_cook_plan(session, d)
        assembly_tasks = generate_assembly_plan(session, d)
        console.print(f"[green]✓[/] {len(cook_tasks)} cook tasks, {len(assembly_tasks)} assembly tasks created")


if __name__ == "__main__":
    cli()
