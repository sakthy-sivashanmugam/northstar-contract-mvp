"""Runner for the 90-day expiry alert job.

Wires real infrastructure (settings, a database session, the file email
sandbox) around the existing `process_90_day_alerts` service. No alert rules
live here.

Run manually from backend/:

    python -m app.jobs.expiry_alerts

Transactions follow the service's contract: the session's own `commit` is
passed in, so each contract's result is committed on its own. On an unexpected
error the current (uncommitted) contract is rolled back, contracts already
committed stay committed, and the session is always closed.
"""

import logging
from collections.abc import Callable
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import SessionLocal
from app.notifications.email import EmailSender, FileEmailSandbox
from app.services.alert_job import AlertRunResult, process_90_day_alerts

logger = logging.getLogger("northstar.alerts")


def run_expiry_alerts(
    *,
    session_factory: Callable[[], Session] = SessionLocal,
    sender: EmailSender | None = None,
    settings: Settings | None = None,
    today: date | None = None,
    now: datetime | None = None,
) -> AlertRunResult:
    """Run one alert pass. Defaults: real session, file sandbox, today's date, current time."""
    settings = settings or get_settings()
    sender = sender or FileEmailSandbox(settings.email_sandbox_dir)
    session = session_factory()
    try:
        return process_90_day_alerts(
            session,
            sender,
            today=today or date.today(),  # same business date as the API (app.api.deps.get_today)
            now=now or datetime.now(UTC),
            shared_mailbox=settings.shared_mailbox_email,
            commit=session.commit,
        )
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def format_summary(result: AlertRunResult) -> str:
    def line(label: str, ids: list[str]) -> str:
        return f"  {label:<8}{len(ids):>3}  {', '.join(ids) if ids else '-'}"

    total = len(result.sent) + len(result.failed) + len(result.skipped)
    return "\n".join(
        [
            "Expiry alert run (email sandbox only, no real email sent)",
            line("Sent", result.sent),
            line("Failed", result.failed),
            line("Skipped", result.skipped),
            f"  {'Total':<8}{total:>3}",
        ]
    )


def main() -> int:
    try:
        result = run_expiry_alerts()
    except Exception as exc:
        logger.exception("Expiry alert run failed")
        print(f"Expiry alert run failed ({type(exc).__name__}). Contracts already processed stay committed.")
        return 1
    print(format_summary(result))
    print(f"Captured emails: {get_settings().email_sandbox_dir}")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    raise SystemExit(main())
