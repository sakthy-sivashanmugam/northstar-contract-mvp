"""In-process scheduler for the expiry alert job (local development / demo).

Runs the existing runner (`run_expiry_alerts`) on a fixed interval in a
background thread, so the synchronous database work never blocks the API's
event loop. The first run starts as soon as the scheduler starts.

Overlap protection: `max_instances=1` means a tick that arrives while the
previous run is still going is skipped, and `coalesce=True` collapses missed
ticks into one run, and a late tick still runs instead of being dropped. Across separate processes, the alert job's row locks and
unique constraint (Stage 5.1) still prevent duplicate alerts.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.jobs.expiry_alerts import format_summary, run_expiry_alerts
from app.services.alert_job import AlertRunResult

logger = logging.getLogger("northstar.alerts")

JOB_ID = "expiry-alerts"


def _run_scheduled(job: Callable[[], AlertRunResult]) -> None:
    try:
        result = job()
    except Exception:
        logger.exception("Scheduled expiry alert run failed")
        return
    logger.info("Scheduled expiry alert run finished\n%s", format_summary(result))


def create_alert_scheduler(
    interval_minutes: int, job: Callable[[], AlertRunResult] = run_expiry_alerts
) -> BackgroundScheduler:
    """A configured, not yet started scheduler with the single expiry-alert job."""
    scheduler = BackgroundScheduler(timezone=UTC)
    scheduler.add_job(
        _run_scheduled,
        trigger=IntervalTrigger(minutes=interval_minutes, timezone=UTC),
        args=[job],
        id=JOB_ID,
        name="90-day expiry alerts",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=None,  # a late tick still runs (once), rather than being dropped
        next_run_time=datetime.now(UTC),  # first run immediately on startup
    )
    return scheduler
