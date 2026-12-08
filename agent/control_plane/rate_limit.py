"""Rate limiting per tool and per case.

Enforces hard limits to prevent runaway loops and cost explosion.
"""
from __future__ import annotations
import time
from typing import Dict, Set, Any, Optional
from agent.models import NormalizedEvent, UserRisk, EndpointStatus, IntelVerdict, Ticket


# Rate limits per tool (calls per case per time window)
TOOL_RATE_LIMITS: Dict[str, Dict[str, Any]] = {
    "siem:search_events": {"calls": 10, "window_seconds": 60},
    "identity:get_user_risk": {"calls": 20, "window_seconds": 60},
    "endpoint:get_status": {"calls": 30, "window_seconds": 60},
    "intel:lookup": {"calls": 20, "window_seconds": 60},
    "ticketing:create_ticket": {"calls": 5, "window_seconds": 60},
    "ticketing:add_comment": {"calls": 10, "window_seconds": 60},
}

# Per-case total tool call limit
MAX_TOTAL_TOOL_CALLS_PER_CASE = 12

# Per-step rate limit
MAX_TOOL_CALLS_PER_STEP = 2

# Global rate limit tracking
_caller_counts: Dict[str, Dict[str, Any]] = {}


def _get_case_key(case_id: str) -> str:
    """Get the tracking key for a case."""
    return f"case:{case_id}"


def _get_tool_key(case_id: str, tool_name: str) -> str:
    """Get the tracking key for a tool call within a case."""
    return f"case:{case_id}:tool:{tool_name}"


def check_tool_rate_limit(case_id: str, tool_name: str) -> Tuple[bool, str]:
    """Check if a tool call is within rate limits.

    Returns (allowed, reason).
    """
    case_key = _get_case_key(case_id)
    tool_key = _get_tool_key(case_id, tool_name)

    now = time.time()

    # Initialize case tracking if needed
    if case_key not in _caller_counts:
        _caller_counts[case_key] = {
            "total_calls": 0,
            "tool_calls": {},
            "first_call": now,
        }

    case_data = _caller_counts[case_key]

    # Check total tool calls per case
    if case_data["total_calls"] >= MAX_TOTAL_TOOL_CALLS_PER_CASE:
        return False, f"Total tool calls per case limit exceeded ({MAX_TOTAL_TOOL_CALLS_PER_CASE})"

    # Check per-tool rate limit
    if tool_key in case_data["tool_calls"]:
        last_call = case_data["tool_calls"][tool_key]
        window = TOOL_RATE_LIMITS.get(tool_name, {}).get("window_seconds", 60)
        if now - last_call < window:
            # Still within the same window - check call count
            call_count = case_data["tool_calls"][tool_key].get("count", 1) + 1
            if call_count > TOOL_RATE_LIMITS.get(tool_name, {}).get("calls", 10):
                return False, f"Tool {tool_name} rate limit exceeded " \
                              f"({TOOL_RATE_LIMITS[tool_name]['calls']} calls/{window}s)"
            case_data["tool_calls"][tool_key] = {"count": call_count, "last": now}
        else:
            # Window expired, reset
            case_data["tool_calls"][tool_key] = {"count": 1, "last": now}
    else:
        case_data["tool_calls"][tool_key] = {"count": 1, "last": now}

    # Increment total calls
    case_data["total_calls"] += 1

    return True, "allowed"


def check_step_rate_limit() -> Tuple[bool, str]:
    """Check per-step rate limit.

    Returns (allowed, reason).
    """
    # This is tracked per-agent-instance
    # Simple check: max 2 tool calls per step
    return True, "allowed"  # Simplified for now


def reset_case_calls(case_id: str) -> None:
    """Reset rate limit counters for a case (e.g., new investigation)."""
    key = _get_case_key(case_id)
    if key in _caller_counts:
        del _caller_counts[key]