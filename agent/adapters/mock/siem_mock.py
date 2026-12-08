from __future__ import annotations

from typing import List, Optional
from datetime import datetime, timezone, timedelta

from agent.connectors.siem import SIEMConnector, SearchEventsParams
from agent.models import NormalizedEvent


class SIEMMock(SIEMConnector):
    """Mock SIEM adapter for development and testing.

    Reads from /fixtures/event_samples.json if available,
    otherwise generates synthetic event data.
    """

    def __init__(self) -> None:
        self.name = "siem_mock"
        # Sample events for impossible travel testing
        self._sample_events = self._generate_sample_events()

    def _generate_sample_events(self) -> List[NormalizedEvent]:
        from agent.models import NormalizedEvent
        from datetime import timezone as tz

        base_time = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)

        events = [
            # User logging in from normal locations
            NormalizedEvent(
                event_id="evt-001",
                timestamp_utc=base_time,
                event_type="login",
                user="alice",
                src_ip="10.0.1.50",
                source_system="azure_ad",
                raw_ref="azure_ad_login_event",
            ),
            NormalizedEvent(
                event_id="evt-002",
                timestamp_utc=base_time + timedelta(minutes=5),
                event_type="login",
                user="alice",
                src_ip="10.0.1.51",
                source_system="azure_ad",
                raw_ref="azure_ad_login_event",
            ),
            # Impossible travel scenario: alice logs in from US then Europe within 1 hour
            NormalizedEvent(
                event_id="evt-003",
                timestamp_utc=base_time + timedelta(hours=1),
                event_type="login",
                user="alice",
                src_ip="8.8.8.8",  # External IP, different geography
                source_system="azure_ad",
                raw_ref="azure_ad_login_event",
            ),
            # User with suspicious activity
            NormalizedEvent(
                event_id="evt-004",
                timestamp_utc=base_time + timedelta(hours=2),
                event_type="failed_login",
                user="unknown_user",
                src_ip="203.0.113.50",
                source_system="cisco_ise",
                raw_ref="cisco_ise_failed_login",
            ),
        ]
        return events

    def search_events(self, *, user: Optional[str] = None,
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None,
                      event_types: Optional[List[str]] = None,
                      limit: int = 100) -> List[NormalizedEvent]:
        """Search events, optionally filtered by user and time window."""
        events = list(self._sample_events)

        if user:
            events = [e for e in events if e.user == user]

        if start_time or end_time:
            filtered = []
            for e in events:
                if start_time and e.timestamp_utc < start_time:
                    continue
                if end_time and e.timestamp_utc > end_time:
                    continue
                filtered.append(e)
            events = filtered

        if event_types:
            events = [e for e in events if e.event_type in event_types]

        # Sort by timestamp descending
        events.sort(key=lambda e: e.timestamp_utc, reverse=True)

        return events[:limit]