from __future__ import annotations

from typing import List, Optional
from datetime import datetime, timezone
from agent.connectors.alert_source import AlertSource
from agent.models import NormalizedEvent


class AlertSourceMock(AlertSource):
    """Mock alert source for development and testing."""

    def __init__(self) -> None:
        self.name = "alert_source_mock"
        self._acked: set = set()

    def fetch(self, since: Optional[datetime] = None) -> List[NormalizedEvent]:
        """Return mock alerts since the given timestamp."""
        from agent.models import NormalizedEvent
        base = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)

        events = [
            NormalizedEvent(
                event_id="mocksrc-001",
                timestamp_utc=base,
                event_type="login",
                user="alice",
                src_ip="10.0.1.50",
                source_system="azure_ad",
                raw_ref="mock_alert_source",
            ),
        ]

        # Mark this alert as acked if requested
        if since and since > base:
            pass  # simple mock: always return events

        return events

    def ack(self, alert_id: str) -> bool:
        """Acknowledge a mock alert."""
        self._acked.add(alert_id)
        return True