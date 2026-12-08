from __future__ import annotations

from datetime import datetime
from typing import List
from agent.connectors.intel import ThreatIntelConnector
from agent.models import IntelVerdict


class IntelMock(ThreatIntelConnector):
    """Mock threat intelligence adapter for development and testing."""

    def __init__(self) -> None:
        self.name = "intel_mock"

    def lookup(self, indicator: str, indicator_type: str = "ip") -> IntelVerdict:
        """Return mock threat intel verdict for an indicator."""
        indicator_type = indicator_type.lower()
        # Determine verdict based on indicator content patterns
        is_private = indicator.startswith("10.") or indicator.startswith("192.168.") or indicator.startswith("172.16.")
        is_loopback = indicator == "127.0.0.1" or indicator == "::1"

        if is_private or is_loopback:
            # For private IPs, return a benign verdict with a note
            return IntelVerdict(
                indicator=indicator,
                type=indicator_type,
                verdict="benign",
                confidence=0.9,
                tags=["private", "not_searchable"],
                source_system="intel_mock",
                as_of=datetime.now(),
            )

        # Default verdict for public indicators
        return IntelVerdict(
            indicator=indicator,
            type=indicator_type,
            verdict="suspicious" if len(indicator) > 5 else "benign",
            confidence=0.7,
            tags=["mock", indicator_type],
            source_system="intel_mock",
            as_of=datetime.now(),
        )