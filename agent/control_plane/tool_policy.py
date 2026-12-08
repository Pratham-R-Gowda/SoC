"""Tool policy - per-tool allowlist by role and risk level.

Determines which tools the agent can access based on its role,
and enforces risk-level limits and approval requirements.
"""
from __future__ import annotations
from typing import Dict, Set, Any, Optional, Tuple
from agent.control_plane.authz import check_role, get_allowed_tools


# Risk levels and their associated tool permissions
RISK_LEVEL_PERMISSIONS: Dict[str, Set[str]] = {
    "low": {
        # READ tools at low risk level
        "siem:search_events",
        "endpoint:get_status",
        "intel:lookup",
        # WRITE_LOW tools
        "ticketing:create_ticket",
    },
    "medium": {
        # All low risk tools plus:
        "identity:get_user_risk",
        "ticketing:add_comment",
    },
    "high": {
        # All medium risk tools plus:
        "endpoint:isolate_host",  # WRITE_HIGH
        "identity:disable_account",  # WRITE_HIGH
    },
}


# WRITE_HIGH tools always require human approval
WRITE_HIGH_TOOLS = {
    "endpoint:isolate_host",
    "identity:disable_account",
}


def check_risk_level(risk_level: str, tool_name: str) -> Optional[str]:
    """Check if a risk level is allowed to use a given tool.

    Returns None if allowed, or error message if not.
    """
    allowed = RISK_LEVEL_PERMISSIONS.get(risk_level, set())
    if tool_name in allowed:
        return None

    # Check if it's a WRITE_HIGH tool - always requires approval
    if tool_name in WRITE_HIGH_TOOLS:
        return f"Tool '{tool_name}' requires human approval (WRITE_HIGH)"

    allowed_str = ", ".join(sorted(allowed)) if allowed else "none"
    return f"Risk level '{risk_level}' not authorized for tool '{tool_name}'. Allowed: {allowed_str}"


def check_approval_required(tool_name: str) -> bool:
    """Check if a tool requires human approval."""
    return tool_name in WRITE_HIGH_TOOLS


def get_tool_risk_level(tool_name: str) -> str:
    """Determine the risk level associated with a tool."""
    for rl, tools in RISK_LEVEL_PERMISSIONS.items():
        if tool_name in tools:
            return rl
    return "unknown"


def get_write_high_tools() -> Set[str]:
    """Return all WRITE_HIGH tools."""
    return WRITE_HIGH_TOOLS.copy()