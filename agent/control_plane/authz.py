"""Authorization for the SOC investigation agent.

Role-based access control. Determines which tools the agent (by role) may use.
Enforced centrally, not inside adapters.

Roles and allowlists are configured in config/policy.yaml.
"""
from __future__ import annotations
from typing import Dict, Set, Any, Optional
from agent.models import (
    NormalizedEvent,
    UserRisk,
    EndpointStatus,
    IntelVerdict,
    Ticket,
)


# Role definitions - what each role can do
ROLE_ALLOWLISTS: Dict[str, Set[str]] = {
    "analyst": {
        # READ tools
        "siem:search_events",
        "identity:get_user_risk",
        "endpoint:get_status",
        "intel:lookup",
        # WRITE_LOW tools
        "ticketing:create_ticket",
        "ticketing:add_comment",
    },
    "investigator": {
        # All analyst permissions plus:
        "endpoint:isolate_host",  # WRITE_HIGH, requires approval
        "ticketing:create_ticket",  # WRITE_LOW
    },
    "admin": {
        # All permissions
        "siem:search_events",
        "identity:get_user_risk",
        "identity:disable_account",
        "endpoint:get_status",
        "endpoint:isolate_host",
        "intel:lookup",
        "ticketing:create_ticket",
        "ticketing:add_comment",
    },
}


def check_role(role: str, tool_name: str) -> bool:
    """Check if a role is allowed to use a given tool.

    Args:
        role: the agent/user role string
        tool_name: the fully qualified tool name (e.g. "siem:search_events")

    Returns:
        True if the role is allowed, False otherwise.
    """
    allowed = ROLE_ALLOWLISTS.get(role, set())
    # Parse "category:method" format
    if ":" in tool_name:
        _, method = tool_name.split(":", 1)
        return method in allowed
    # Legacy format - check if tool_name is in allowed
    return tool_name in allowed


def get_allowed_tools(role: str) -> Set[str]:
    """Return the set of tool names allowed for a given role."""
    return ROLE_ALLOWLISTS.get(role, set())


def validate_tool_usage(role: str, tool_name: str) -> Optional[str]:
    """Validate that a role can use a tool.

    Returns None if valid, or an error message string if invalid.
    """
    if check_role(role, tool_name):
        return None
    allowed = ", ".join(sorted(ROLE_ALLOWLISTS.get(role, set())))
    return f"Role '{role}' not authorized for tool '{tool_name}'. Allowed: {allowed}"