from __future__ import annotations
from typing import Protocol, Optional
from agent.models import UserRisk


class IdentityConnector(Protocol):
    """Port for identity and user risk operations."""

    def get_user_risk(self, user: str) -> UserRisk:
        """Return the current risk profile for a user.

        The adapter retrieves the latest risk score and factors from the
        identity/security platform. This is a READ operation only.
        """
        ...

    def disable_account(self, user: str) -> Dict[str, Any]:
        """Disable a user account.

        This is a WRITE_HIGH operation. The caller must have explicit
        approval via the approval gate. Returns a dict with at minimum:
        - success: bool
        - method: how the account was disabled (e.g., "api", "console")
        - result_id: citation for audit log
        """
        ...