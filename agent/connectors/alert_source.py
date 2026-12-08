from __future__ import annotations
from typing import Protocol, Optional, List
from datetime import datetime
from agent.models import NormalizedEvent


class AlertSource(Protocol):
    """Port for alert source ingestion (SIEM polling, webhook, etc.)."""

    def fetch(self, since: Optional[datetime] = None) -> List[NormalizedEvent]:
        """Fetch new alerts since the given timestamp.

        Returns a list of NormalizedEvent objects. The agent only ever sees
        the canonical schema; raw vendor payload is kept in raw_ref only for audit.
        """
        ...

    def ack(self, alert_id: str) -> bool:
        """Acknowledge an alert to clear it from the source.

        Returns True if acknowledgement was accepted.
        """
        ...