from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from agent.connectors.endpoint import EndpointConnector
from agent.models import EndpointStatus


class EndpointMock(EndpointConnector):
    """Mock endpoint adapter for development and testing."""

    def __init__(self) -> None:
        self.name = "endpoint_mock"

    def get_status(self, host: str) -> EndpointStatus:
        """Return mock endpoint status."""
        from agent.models import NormalizedEvent
        return EndpointStatus(
            host=host,
            online=True,
            isolated=False,
            last_seen=datetime.now(timezone.utc),
            os="Linux",
            risk="low",
            source_system="endpoint_mock",
        )

    def isolate_host(self, host: str) -> dict:
        """Simulate host isolation (write is logged, not executed)."""
        return {
            "success": True,
            "method": "simulated",
            "result_id": f"mock_isolate_{host}",
            "note": f"Host {host} would be isolated in live mode",
        }