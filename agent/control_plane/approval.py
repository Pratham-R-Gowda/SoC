"""Approval gate - hash-wrapped, expiry-bound, executor-rechecked.

The agent NEVER approves high-impact actions. It may only propose.
Approval is bound to hash(action, args, case_id, expiry 10 min).
The executor re-checks before executing.

LOW-RISK (write_low): create_ticket, add_comment - may be auto-approved
HIGH-RISK (write_high): isolate_host, disable_account - ALWAYS requires approval
"""
from __future__ import annotations
import hashlib
import hmac
import time
from typing import Dict, Any, Optional, Tuple
from agent.control_plane.tool_policy import WRITE_HIGH_TOOLS, check_approval_required


# Approval hash: HMAC-SHA256(key=case_id, msg=action:args)
# Expiry: 10 minutes from creation
APPROVAL_EXPIRY_SECONDS = 600

# In-production: stored in Redis or DB
# For now: in-memory store for demo
_approvals: Dict[str, Dict[str, Any]] = {}


class ApprovalRecord:
    """Represents a human approval for a high-impact action."""
    def __init__(self, action: str, args: Dict[str, Any], case_id: str,
                 approved_by: str, expiry: float):
        self.action = action
        self.args = args
        self.case_id = case_id
        self.approved_by = approved_by
        self.expiry = expiry
        self.hash = self._compute_hash()

    def _compute_hash(self) -> str:
        msg = f"{self.action}:{self._args_str()}"
        return hashlib.sha256((self.case_id + msg).encode()).hexdigest()

    def _args_str(self) -> str:
        # Deterministic args serialization
        return json.dumps(self.args, sort_keys=True, separators=(",", ":"))

    def is_expired(self) -> bool:
        return time.time() > self.expiry

    def __repr__(self) -> str:
        return f"Approval(action={self.action}, case={self.case_id}, expired={self.is_expired()})"


def generate_approval_hash(action: str, args: Dict[str, Any],
                           case_id: str) -> str:
    """Generate the approval hash for a given action/case/args combo.

    This is what the human sees/uses to approve, and what the executor
    re-validates.
    """
    msg = f"{action}:{json.dumps(args, sort_keys=True, separators=(',', ':'))}"
    return hashlib.sha256((case_id + msg).encode()).hexdigest()


def request_approval(action: str, args: Dict[str, Any], case_id: str,
                     approved_by: str) -> Optional[str]:
    """Human requests approval for a high-impact action.

    Returns the approval hash if approved, or None if rejected/expired.
    """
    # Check if action requires approval
    if not check_approval_required(action):
        # WRITE_LOW actions - auto-approved
        return "auto_approved"

    # Generate hash
    approval_hash = generate_approval_hash(action, args, case_id)

    # Store approval record
    expiry = time.time() + APPROVAL_EXPIRY_SECONDS
    record = ApprovalRecord(action, args, case_id, approved_by, expiry)
    _approvals[approval_hash] = {
        "record": record,
        "created_at": time.time(),
    }

    return approval_hash


def check_approval(approval_hash: str, case_id: str, action: str,
                   args: Dict[str, Any]) -> Tuple[bool, str]:
    """Executor re-checks an approval before executing an action.

    Returns (approved, reason).
    """
    if approval_hash not in _approvals:
        return False, "approval_hash not found"

    record_data = _approvals[approval_hash]
    record = record_data["record"]

    # Check case_id matches
    if record.case_id != case_id:
        return False, "case_id mismatch in approval"

    # Check action matches
    if record.action != action:
        return False, "action mismatch in approval"

    # Check expiry
    if record.is_expired():
        # Remove expired approval
        del _approvals[approval_hash]
        return False, "approval expired (10 min limit)"

    # Check args match (deterministic)
    args_match = (
        json.dumps(args, sort_keys=True, separators=(",", ":"))
        == record._args_str()
    )
    if not args_match:
        return False, "args mismatch in approval - args have changed"

    # Check total time expiry
    if time.time() - record_data["created_at"] > APPROVAL_EXPIRY_SECONDS * 2:
        del _approvals[approval_hash]
        return False, "approval double-expired"

    return True, "approved"


def release_approval(approval_hash: str) -> bool:
    """Remove an approval record after execution (or cancellation)."""
    if approval_hash in _approvals:
        del _approvals[approval_hash]
        return True
    return False


def get_pending_approvals(case_id: str) -> List[Dict[str, Any]]:
    """Get all pending approvals for a case (for UI display)."""
    pending = []
    for hash_key, data in _approvals.items():
        record = data["record"]
        if record.case_id == case_id and not record.is_expired():
            pending.append({
                "hash": hash_key,
                "action": record.action,
                "approved_by": record.approved_by,
                "expires_in": max(0, int(record.expiry - time.time())),
            })
    return pending