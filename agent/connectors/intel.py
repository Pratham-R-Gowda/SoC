from __future__ import annotations
from typing import Protocol, Optional
from agent.models import IntelVerdict


class ThreatIntelConnector(Protocol):
    """Port for threat intelligence lookup."""

    def lookup(self, indicator: str, indicator_type: str = "ip") -> IntelVerdict:
        """Look up threat intelligence for a given indicator.

        indicator_type must be one of: "ip", "domain", "hash".
        indicator must pass SSRF checks (public only; private/loopback/
        link-local/metadata blocked).

        Returns a typed verdict with confidence and source attribution.
        """
        ...