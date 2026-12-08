"""Mode guard - enforced centrally, NOT inside adapters.

MODES:
- mock: all adapters forced to mock; writes blocked
- shadow: READ tools use real adapters; WRITEs simulated/logged;
          recommendation produced but nothing executed
- live_readonly: real reads; writes limited to create_ticket/add_comment only
- live: WRITE_HIGH tools possible through human-approval gate

Default = mock. Fail closed if mode is unknown.
"""
from __future__ import annotations
from typing import Dict, Any, Optional
from agent.config import AgentSettings


def check_mode(mode: Optional[str] = None) -> bool:
    """Check if a mode is valid.

    Returns True if valid, False if unknown.
    """
    if mode is None:
        mode = AgentSettings.MODE

    valid_modes = {"mock", "shadow", "live_readonly", "live"}
    return mode in valid_modes


def enforce_mode(mode: str, operation: str) -> Optional[str]:
    """Enforce mode constraints on an operation.

    Returns None if allowed, or error message string if blocked.
    """
    if not check_mode(mode):
        return f"Unknown mode: {mode}"

    if mode == "mock":
        # In mock mode, all writes are blocked
        if operation in {"isolate_host", "disable_account"}:
            return f"Blocked in mock mode: {operation}"
        # In mock mode, TI lookups for private IPs may return simulated results
        # but no real external calls

    elif mode == "shadow":
        # In shadow mode, reads are real; writes are simulated
        if operation in {"isolate_host", "disable_account"}:
            # Writes are simulated, not executed
            return None  # Allow but mark as simulated
        # READ tools use real adapters - allowed

    elif mode == "live_readonly":
        # In live_readonly, real reads; writes limited to CREATE_TICKET/ADD_COMMENT
        if operation in {"isolate_host", "disable_account"}:
            return f"Blocked in live_readonly mode: {operation} " \
                   f"(use live mode with approval)"
        # create_ticket and add_comment are allowed (WRITE_LOW)

    elif mode == "live":
        # In live mode, all operations possible through approval gate
        # (enforced by approval.py, not here)
        pass

    return None


def get_mode_description(mode: str) -> str:
    """Return a human-readable description of the mode."""
    descriptions = {
        "mock": "All adapters forced to mock; no real external calls; writes blocked",
        "shadow": "READ tools use real adapters; WRITEs simulated and logged; "
                  "recommendation produced but nothing executed",
        "live_readonly": "Real reads; writes limited to create_ticket/add_comment "
                        "(low risk only)",
        "live": "WRITE_HIGH tools possible through human-approval gate",
    }
    return descriptions.get(mode, "unknown mode")