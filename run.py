"""
run.py — Single entry point for the MVP Lead Hunter system.

Usage:
    python run.py              # Start scrapers + dashboard together
    python run.py --scraper    # Scrapers only (no web server)
    python run.py --dashboard  # Dashboard only (no scrapers)
    python run.py --once       # Run all fetchers once and exit
"""
import os, sys, asyncio, argparse
from dotenv import load_dotenv

load_dotenv()

from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def print_banner():
    console.print(Panel.fit(
        "[bold cyan]MVP Lead Hunter v3.0[/bold cyan]\n"
        "[dim]Mode A: Client Leads | Mode B: Freelance | Mode C: Permanent[/dim]",
        border_style="cyan"
    ))

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_row("[green]Gemini API[/green]", "✓ Free" if os.getenv("GEMINI_API_KEY") else "[red]✗ Not set[/red]")
    table.add_row("[blue]Twitter API[/blue]", "✓ Set" if os.getenv("X_BEARER_TOKEN") else "[yellow]— Skipped[/yellow]")
    table.add_row("[orange3]Reddit API[/orange3]", "✓ Set" if os.getenv("REDDIT_CLIENT_ID") else "[yellow]— Skipped[/yellow]")
    table.add_row("[blue]Telegram API[/blue]", "✓ Set" if os.getenv("TELEGRAM_API_ID") else "[yellow]— Skipped[/yellow]")
    table.add_row("[blue]Telegram Bot[/blue]", "✓ Set" if os.getenv("TELEGRAM_BOT_TOKEN") else "[yellow]— No alerts[/yellow]")
    console.print(table)
    console.print()


async def run_once():
    """Run every fetcher a single time — useful for testing."""
    from scheduler import (
        TwitterLeadFetcher, RedditLeadFetcher, IndieHackersFetcher,
        RemoteOKFetcher, HackerNewsJobsFetcher, WeWorkRemotelyFetcher,
        RemotiveFetcher, UpworkFetcher, FreelancerFetcher,
        TwitterHiringFetcher, IndeedFetcher, HackerNewsPermanentFetcher,
        BaytFetcher, GulfTalentFetcher, NaukriFetcher, OttaFetcher, DiceFetcher,
        run_fetcher,
    )
    from storage.database import init_db

    await init_db()
    logger.info("Running all fetchers once...")

    # Fast fetchers (no Playwright) — list of (fetcher, hint) tuples
    fast_fetchers: list = [
        (RedditLeadFetcher(), None),
        (IndieHackersFetcher(), None),
        (RemoteOKFetcher(), "B"),
        (HackerNewsJobsFetcher(), None),
        (WeWorkRemotelyFetcher(), "B"),
        (RemotiveFetcher(), "B"),
        (UpworkFetcher(), "B"),
        (FreelancerFetcher(), "B"),
        (IndeedFetcher(), "C"),
        (HackerNewsPermanentFetcher(), "C"),
        (BaytFetcher(), "C"),
        (GulfTalentFetcher(), "C"),
        (NaukriFetcher(), "C"),
        (OttaFetcher(), "C"),
        (DiceFetcher(), "C"),
    ]
    if os.getenv("X_BEARER_TOKEN"):
        fast_fetchers.append((TwitterHiringFetcher(), "C"))
        fast_fetchers.append((TwitterLeadFetcher(), None))

    tasks = [run_fetcher(fetcher, hint) for fetcher, hint in fast_fetchers]
    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("All fetchers completed.")


async def run_scheduler_only():
    from storage.database import init_db
    from scheduler import build_scheduler

    await init_db()
    scheduler = build_scheduler()
    scheduler.start()
    logger.info("Scheduler started. Running all jobs immediately on startup...")

    # Trigger all jobs once immediately
    for job in scheduler.get_jobs():
        job.modify(next_run_time=__import__("datetime").datetime.now())

    try:
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Scheduler stopped.")


def run_dashboard_only():
    import uvicorn
    host = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    port = int(os.getenv("DASHBOARD_PORT", "8000"))
    logger.info(f"Starting dashboard at http://{host}:{port}")
    uvicorn.run("dashboard.app:app", host=host, port=port, reload=False)


async def run_all():
    """Run scheduler in background, dashboard in foreground."""
    import uvicorn
    from storage.database import init_db
    from scheduler import build_scheduler
    import datetime

    await init_db()

    scheduler = build_scheduler()
    scheduler.start()

    # Fire all jobs once immediately
    for job in scheduler.get_jobs():
        job.modify(next_run_time=datetime.datetime.now())

    host = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    port = int(os.getenv("DASHBOARD_PORT", "8000"))

    config = uvicorn.Config("dashboard.app:app", host=host, port=port, reload=False)
    server = uvicorn.Server(config)

    logger.info(f"Dashboard: http://{host}:{port}")
    logger.info("Scheduler: running all platforms")

    try:
        await server.serve()
    finally:
        scheduler.shutdown()


def main():
    print_banner()

    parser = argparse.ArgumentParser(description="MVP Lead Hunter")
    parser.add_argument("--scraper", action="store_true", help="Scrapers only, no dashboard")
    parser.add_argument("--dashboard", action="store_true", help="Dashboard only, no scrapers")
    parser.add_argument("--once", action="store_true", help="Run all fetchers once and exit")
    args = parser.parse_args()

    if args.once:
        asyncio.run(run_once())
    elif args.scraper:
        asyncio.run(run_scheduler_only())
    elif args.dashboard:
        run_dashboard_only()
    else:
        asyncio.run(run_all())


if __name__ == "__main__":
    main()
