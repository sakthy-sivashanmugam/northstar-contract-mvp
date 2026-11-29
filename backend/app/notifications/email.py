"""Email notification adapter: sandbox implementations only.

The alert job depends on the `EmailSender` protocol, never on a concrete
transport. The MVP ships two sandboxes and no real mail transport (see
CLAUDE.md: "Never send real email"):

- `InMemoryEmailSandbox`: keeps captured messages in a list (tests).
- `FileEmailSandbox`: writes each captured message as a JSON file in a local
  directory (local development), so it can be opened and inspected.

A sender reports a failed capture by raising `EmailDeliveryError`.
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4


@dataclass(frozen=True)
class EmailMessage:
    recipient: str
    subject: str
    body: str


@dataclass(frozen=True)
class CapturedEmail:
    recipient: str
    subject: str
    body: str
    captured_at: datetime


class EmailDeliveryError(Exception):
    """The message could not be captured/delivered. Safe to show in alert records."""


class EmailSender(Protocol):
    def send(self, message: EmailMessage, now: datetime) -> CapturedEmail: ...


class InMemoryEmailSandbox:
    """Captures messages in memory. Nothing leaves the process."""

    def __init__(self) -> None:
        self.outbox: list[CapturedEmail] = []

    def send(self, message: EmailMessage, now: datetime) -> CapturedEmail:
        captured = CapturedEmail(message.recipient, message.subject, message.body, now)
        self.outbox.append(captured)
        return captured


class FileEmailSandbox:
    """Captures each message as `<timestamp>-<id>.json` in a local directory."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def send(self, message: EmailMessage, now: datetime) -> CapturedEmail:
        captured = CapturedEmail(message.recipient, message.subject, message.body, now)
        record = asdict(captured) | {"captured_at": now.isoformat()}
        path = self.directory / f"{now:%Y%m%dT%H%M%S}-{uuid4().hex[:8]}.json"
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        except OSError as exc:
            raise EmailDeliveryError(f"Email sandbox could not write the message: {exc.strerror}") from exc
        return captured
