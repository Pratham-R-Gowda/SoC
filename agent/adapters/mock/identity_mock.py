from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from agent.connectors.identity import IdentityConnector
from agent.models import UserRisk


class IdentityMock(IdentityConnector):
    """Mock identity adapter for development and testing."""

    def __init__(self) -> None:
        self.name = "identity_mock"

    def get_user_risk(self, user: str) -> UserRisk:
        """Return mock risk profile for a user."""
        import random
        score = random.randint(0, 100)
        level = "high" if score >= 70 else "medium" if score >= 30 else "low"
        return UserRisk(
            user=user,
            score=score,
            level=level,
            factors=["mock_factor"] if score > 50 else [],
            source_system="identity_mock",
            as_of=datetime.now(timezone.utc),
        )

    def disable_account(self, user: str) -> dict:
        """Simulate disabling a user account (write is logged, not executed)."""
        return {
            "success": True,
            "method": "simulated",
            "result_id": f"mock_disable_{user}",
            "note": f"Account {user} would be disabled in live mode",
        }