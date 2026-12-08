from __future__ import annotations
from typing import List, Protocol, Optional
from datetime import datetime

from agent.models import NormalizedEvent


class SIEMConnector(Protocol):
    """Port for SIEM event search.

    The agent may only search with validated parameters:
    - user (optional): filter by user identifier
    - start_time, end_time: UTC time window
    - event_types: optional list of event type strings
    - limit: maximum number of results (enforced by policy)
    Returns normalized events with result_id for citations.
    """

    def search_events(self, *, user: Optional[str] = None,
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None,
                      event_types: Optional[List[str]] = None,
                      limit: int = 100) -> List[NormalizedEvent]:
        """Search for security-related events in the SIEM.

        The real adapter converts these validated params into SPL/KQL/API calls
        using parameter binding/escaping. No raw queries are constructed by the model.
        """
        ...


class SearchEventsParams:
    """Validated parameter object for SIEM search."""

    def __init__(self, *, user: Optional[str] = None,
                 start_time: Optional[str] = None,
                 end_time: Optional[str] = None,
                 event_types: Optional[List[str]] = None,
                 limit: int = 100):
        self.user = user
        self.start_time = start_time
        self.end_time = end_time
        self.event_types = event_types or []
        self.limit = min(limit, 1000)  # hard cap enforced by policy