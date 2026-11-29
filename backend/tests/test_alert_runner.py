"""Tests for the expiry-alert runner and its scheduler (Stage 5.2).

Time is never waited on: scheduler tests use events with timeouts, and the
API lifespan tests replace the scheduler with a fake.
"""

import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from apscheduler.events import EVENT_JOB_MAX_INSTANCES, JobEvent
from apscheduler.triggers.interval import IntervalTrigger
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

import app.main as main_module
from app.core.config import Settings, get_settings
from app.jobs import expiry_alerts
from app.jobs.expiry_alerts import format_summary, run_expiry_alerts
from app.jobs.scheduler import JOB_ID, create_alert_scheduler
from app.models import AlertLog, AlertStatus, AuditLog, Contract, Supplier, User
from app.notifications.email import FileEmailSandbox, InMemoryEmailSandbox
from app.services.alert_job import AlertRunResult
from tests.conftest import API_TODAY

NOW = datetime(2027, 3, 15, 7, 0, tzinfo=UTC)
WAIT = 5  # seconds; an upper bound only, tests finish as soon as the event fires


class FakeSession:
    """Records the transaction calls the runner makes."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def commit(self) -> None:
        self.calls.append("commit")

    def rollback(self) -> None:
        self.calls.append("rollback")

    def close(self) -> None:
        self.calls.append("close")


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


def _settings(tmp_path: Path) -> Settings:
    return get_settings().model_copy(update={"email_sandbox_dir": tmp_path, "shared_mailbox_email": "shared@x.example"})


# --- Runner ------------------------------------------------------------------


def test_runner_passes_real_commit_and_configured_dependencies(
    fake_session: FakeSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def fake_process(session: Any, sender: Any, **kwargs: Any) -> AlertRunResult:
        seen.update(session=session, sender=sender, **kwargs)
        kwargs["commit"]()
        return AlertRunResult()

    monkeypatch.setattr(expiry_alerts, "process_90_day_alerts", fake_process)

    run_expiry_alerts(session_factory=lambda: fake_session, settings=_settings(tmp_path))  # type: ignore[arg-type,return-value]

    assert seen["session"] is fake_session
    assert seen["commit"] == fake_session.commit  # the session's own commit, not a wrapper or no-op
    assert isinstance(seen["sender"], FileEmailSandbox) and seen["sender"].directory == tmp_path
    assert seen["shared_mailbox"] == "shared@x.example"
    assert seen["now"].tzinfo is not None
    assert fake_session.calls == ["commit", "close"]


def test_unexpected_error_rolls_back_and_closes(
    fake_session: FakeSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing_process(session: Any, sender: Any, **kwargs: Any) -> AlertRunResult:
        kwargs["commit"]()  # an earlier contract committed
        raise RuntimeError("boom")

    monkeypatch.setattr(expiry_alerts, "process_90_day_alerts", failing_process)

    with pytest.raises(RuntimeError, match="boom"):
        run_expiry_alerts(session_factory=lambda: fake_session, settings=_settings(tmp_path))  # type: ignore[arg-type,return-value]

    # The earlier commit is not undone; only the current transaction is rolled back.
    assert fake_session.calls == ["commit", "rollback", "close"]


def test_summary_lists_ids_and_totals() -> None:
    result = AlertRunResult(sent=["NS-CON-1001", "NS-CON-1002"], failed=["NS-CON-1003"], skipped=[])
    assert format_summary(result) == "\n".join(
        [
            "Expiry alert run (email sandbox only, no real email sent)",
            "  Sent      2  NS-CON-1001, NS-CON-1002",
            "  Failed    1  NS-CON-1003",
            "  Skipped   0  -",
            "  Total     3",
        ]
    )


def test_main_prints_summary_and_returns_zero(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(expiry_alerts, "run_expiry_alerts", lambda: AlertRunResult(sent=["NS-CON-1001"]))
    assert expiry_alerts.main() == 0
    out = capsys.readouterr().out
    assert "Sent      1  NS-CON-1001" in out
    assert "Total     1" in out


def test_main_reports_failure_without_details(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def boom() -> AlertRunResult:
        raise RuntimeError("password=secret internal detail")

    monkeypatch.setattr(expiry_alerts, "run_expiry_alerts", boom)
    assert expiry_alerts.main() == 1
    out = capsys.readouterr().out
    assert "failed (RuntimeError)" in out
    assert "secret" not in out


def test_runner_end_to_end_on_seed_data(session: Session) -> None:
    """Real service, real per-contract commits (savepoints inside the rolled-back test transaction)."""
    from app.db.seed import seed

    for model in (AuditLog, AlertLog, Contract, Supplier, User):
        session.execute(delete(model))
    seed(session, API_TODAY)
    session.commit()
    conn = session.connection()
    opened: list[Session] = []

    def factory() -> Session:
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        opened.append(s)
        return s

    sandbox = InMemoryEmailSandbox()
    result = run_expiry_alerts(session_factory=factory, sender=sandbox, today=API_TODAY, now=NOW)

    assert result.sent and result.failed == [] and result.skipped == []
    assert len(sandbox.outbox) == len(result.sent)
    sent = session.scalars(select(AlertLog).where(AlertLog.status == AlertStatus.SENT)).all()
    assert len(sent) == len(result.sent)  # committed, visible to another session
    assert len(opened) == 1 and not opened[0].in_transaction()  # closed

    again = run_expiry_alerts(session_factory=factory, sender=sandbox, today=API_TODAY, now=NOW)
    assert again == AlertRunResult()  # idempotent through the runner too


# --- Scheduler ---------------------------------------------------------------


def test_scheduler_job_configuration() -> None:
    scheduler = create_alert_scheduler(15, job=lambda: AlertRunResult())
    job = scheduler.get_job(JOB_ID)
    assert job is not None
    assert isinstance(job.trigger, IntervalTrigger)
    assert job.trigger.interval.total_seconds() == 15 * 60
    assert job.max_instances == 1
    assert job.coalesce is True
    assert job.misfire_grace_time is None


def test_scheduler_invokes_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    """The default job is the existing runner, called through the scheduled wrapper."""
    called = threading.Event()

    def fake_runner() -> AlertRunResult:
        called.set()
        return AlertRunResult()

    scheduler = create_alert_scheduler(60, job=fake_runner)
    job = scheduler.get_job(JOB_ID)
    assert job is not None
    job.func(*job.args)  # what the scheduler calls on each tick
    assert called.is_set()

    default_job = create_alert_scheduler(60).get_job(JOB_ID)
    assert default_job is not None and default_job.args == (run_expiry_alerts,)


def test_scheduled_wrapper_logs_and_survives_job_error(caplog: pytest.LogCaptureFixture) -> None:
    def failing() -> AlertRunResult:
        raise RuntimeError("db down")

    job = create_alert_scheduler(60, job=failing).get_job(JOB_ID)
    assert job is not None
    job.func(*job.args)  # must not raise into the scheduler thread
    assert "Scheduled expiry alert run failed" in caplog.text


@pytest.fixture
def started() -> Iterator[list[Any]]:
    """Collects schedulers started by a test and always shuts them down."""
    schedulers: list[Any] = []
    yield schedulers
    for s in schedulers:
        if s.running:
            s.shutdown(wait=False)


def test_scheduler_runs_on_startup_and_shuts_down_cleanly(started: list[Any]) -> None:
    ran = threading.Event()

    def job() -> AlertRunResult:
        ran.set()
        return AlertRunResult()

    scheduler = create_alert_scheduler(60, job=job)
    started.append(scheduler)
    scheduler.start()
    assert scheduler.running
    assert ran.wait(WAIT)  # first run fires immediately on startup

    scheduler.shutdown(wait=True)
    assert not scheduler.running


def test_scheduler_does_not_overlap_runs(started: list[Any]) -> None:
    """A tick that arrives while a run is still in progress is skipped, not run in parallel."""
    in_progress = threading.Event()
    release = threading.Event()
    rejected = threading.Event()
    calls: list[int] = []

    def slow_job() -> AlertRunResult:
        calls.append(1)
        in_progress.set()
        release.wait(WAIT)
        return AlertRunResult()

    scheduler = create_alert_scheduler(60, job=slow_job)

    def on_max_instances(event: JobEvent) -> None:
        if event.job_id == JOB_ID:
            rejected.set()

    scheduler.add_listener(on_max_instances, EVENT_JOB_MAX_INSTANCES)
    started.append(scheduler)
    scheduler.start()
    try:
        assert in_progress.wait(WAIT)
        job = scheduler.get_job(JOB_ID)
        assert job is not None
        job.modify(next_run_time=datetime.now(UTC))  # force another tick while the first is running
        assert rejected.wait(WAIT)
        assert len(calls) == 1
    finally:
        release.set()
        scheduler.shutdown(wait=True)
    assert len(calls) == 1


# --- API lifespan ------------------------------------------------------------


class FakeScheduler:
    def __init__(self, interval_minutes: int) -> None:
        self.interval_minutes = interval_minutes
        self.events: list[str] = []

    def start(self) -> None:
        self.events.append("start")

    def shutdown(self, wait: bool = True) -> None:
        self.events.append(f"shutdown(wait={wait})")


def _app_with(monkeypatch: pytest.MonkeyPatch, enabled: bool) -> tuple[Any, list[FakeScheduler]]:
    created: list[FakeScheduler] = []

    def factory(interval_minutes: int) -> FakeScheduler:
        created.append(FakeScheduler(interval_minutes))
        return created[-1]

    settings = get_settings().model_copy(
        update={"alert_scheduler_enabled": enabled, "alert_job_interval_minutes": 30}
    )
    monkeypatch.setattr(main_module, "get_settings", lambda: settings)
    monkeypatch.setattr(main_module, "create_alert_scheduler", factory)
    return main_module.create_app(), created


def test_api_starts_and_stops_scheduler(monkeypatch: pytest.MonkeyPatch) -> None:
    app, created = _app_with(monkeypatch, enabled=True)
    with TestClient(app):
        assert len(created) == 1
        assert created[0].interval_minutes == 30
        assert created[0].events == ["start"]
    assert created[0].events == ["start", "shutdown(wait=True)"]


def test_api_without_scheduler_when_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    app, created = _app_with(monkeypatch, enabled=False)
    with TestClient(app):
        pass
    assert created == []


def test_tests_run_with_scheduler_disabled() -> None:
    assert get_settings().alert_scheduler_enabled is False


def test_scheduler_settings_defaults_and_bounds() -> None:
    base = {"postgres_db": "x", "postgres_user": "x", "postgres_password": "x", "_env_file": None}
    defaults = Settings(**base, alert_scheduler_enabled=True)  # type: ignore[arg-type]
    assert defaults.alert_job_interval_minutes == 60
    with pytest.raises(ValueError):
        Settings(**base, alert_job_interval_minutes=0)  # type: ignore[arg-type]
