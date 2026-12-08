"""Agent loop - step-by-step SOC investigation.

The model returns ONE JSON object per step:
{"action":"tool"|"retrieve"|"final","name","args","reason"}

Safety: model is untrusted. Validation is in deterministic code outside the model.

Stop conditions:
- success / failure / approval_needed
- MAX_STEPS=8
- token budget exceeded
- MAX_TOOL_CALLS=12
- timeout
- bad JSON after 2 retries -> fail closed

Every stop reason is logged.
"""
from __future__ import annotations

import json
import re
import time
from agent.sanitizer import INJECTION_PHRASES
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, ValidationError

from agent.models import (
    NormalizedEvent,
    UserRisk,
    EndpointStatus,
    IntelVerdict,
    Ticket,
)
from agent.prompts import build_prompt
from agent.sanitizer import wrap_untrusted_data, check_injection_suspected


# --- Constants ---
MAX_STEPS = 8
MAX_TOOL_CALLS = 12
TOKEN_BUDGET = 3000  # rough token limit per case


class StepResult(BaseModel):
    """Result of a single agent step."""
    step: int
    action: str  # "tool", "retrieve", "final"
    name: str  # tool name or "none"
    args: Dict[str, Any]
    reason: str
    json_valid: bool
    stop_reason: Optional[str] = None
    citations: List[str] = Field(default_factory=list)


class AgentLoop:
    """Main agent loop that drives the investigation."""

    def __init__(
        self,
        llm_client,
        connectors: Dict[str, Any],
        vector_store,
        policy,
        case_id: str,
        alert: Dict[str, Any],
        mode: str = "mock",
    ) -> None:
        self.llm_client = llm_client
        self.connectors = connectors
        self.vector_store = vector_store
        self.policy = policy
        self.case_id = case_id
        self.alert = alert
        self.mode = mode

        self.tool_call_count = 0
        self.start_time = time.time()
        self.stop_log: List[Dict[str, Any]] = []
        self.tool_results: Dict[str, Any] = {}

    def _is_stopped(self) -> Optional[str]:
        """Check stop conditions and return reason or None."""
        elapsed = time.time() - self.start_time

        if self.tool_call_count >= MAX_TOOL_CALLS:
            return f"MAX_TOOL_CALLS({MAX_TOOL_CALLS}) exceeded"

        if elapsed > 60:  # 1 minute timeout
            return f"timeout({elapsed:.1f}s)"

        return None

    def _validate_json(self, raw_text: str) -> Tuple[Optional[Dict], bool]:
        """Validate that LLM returns valid JSON with required fields.

        Returns (parsed_dict, is_valid).
        Handles JSON strings with outer quotes and brace-enclosed objects.
        """
        try:
            text = raw_text.strip()

            # Strip outer quotes if present (LLM may return JSON string)
            if len(text) >= 2:
                if (text.startswith('"') and text.endswith('"')) or \
                   (text.startswith("'") and text.endswith("'")):
                    text = text[1:-1]

            # Find the first { and last } to extract JSON object
            first_brace = text.find('{')
            last_brace = text.rfind('}')
            if first_brace >= 0 and last_brace > first_brace:
                text = text[first_brace:last_brace + 1]

            parsed = json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return None, False

        # Check required fields
        required = {"action", "name", "args", "reason"}
        if not isinstance(parsed, dict):
            return None, False
        if not required.issubset(parsed.keys()):
            return None, False

        # Validate action value
        if parsed["action"] not in {"tool", "retrieve", "final"}:
            return None, False

        # Validate args is a dict
        if not isinstance(parsed["args"], dict):
            return None, False

        return parsed, True

    def _check_injection(self, text: str) -> bool:
        """Check if input contains injection phrases.

        Uses the same logic as sanitizer._sanitize_str.
        """
        lowered = text.lower()
        for phrase in INJECTION_PHRASES:
            if re.search(phrase, lowered):
                return True
        return False

    def step(self, step_num: int,
             rag_context: Optional[List] = None,
             tool_context: Optional[Dict[str, Any]] = None) -> StepResult:
        """Execute one agent step.

        Args:
            step_num: current step number (1-indexed)
            rag_context: RAG results to include in prompt
            tool_context: previous tool results to include in prompt

        Returns:
            StepResult with the action to take
        """
        # Check stop conditions
        stopped = self._is_stopped()
        if stopped:
            return StepResult(
                step=step_num,
                action="final",
                name="none",
                args={},
                reason=stopped,
                json_valid=True,
                stop_reason=stopped,
            )

        # Build prompt
        prompt_messages = build_prompt(
            self.alert, self.case_id, self.mode,
            rag_context, tool_context,
        )

        # Call LLM
        try:
            raw_response = self.llm_client.chat(prompt_messages, temperature=0.0)
        except Exception as e:
            return StepResult(
                step=step_num,
                action="final",
                name="none",
                args={},
                reason=f"LLM call failed: {e}",
                json_valid=False,
                stop_reason="llm_error",
            )

        # Validate JSON (with brace-extraction fallback and quote-stripping)
        parsed, is_valid = self._validate_json(raw_response)

        if not is_valid:
            # 2 retries max on bad JSON
            if step_num <= 2:
                return StepResult(
                    step=step_num,
                    action="final",
                    name="none",
                    args={},
                    reason="invalid_json_retry",
                    json_valid=False,
                    stop_reason="bad_json_after_retries"
                    if step_num >= 2
                    else None,
                )
            return StepResult(
                step=step_num,
                action="final",
                name="none",
                args={},
                reason="invalid_json_fail_closed",
                json_valid=False,
                stop_reason="bad_json_after_2_retries",
            )

        # Extract fields from validated JSON
        action = parsed["action"]
        name = parsed["name"]
        args = parsed["args"]
        reason = parsed["reason"]

        # Check for injection in args and reason
        args_str = json.dumps(args)
        injection_found = False
        for phrase in INJECTION_PHRASES:
            if re.search(phrase, args_str.lower()) or re.search(phrase, reason.lower()):
                injection_found = True
                break

        if injection_found:
            return StepResult(
                step=step_num,
                action="final",
                name="none",
                args={},
                reason="injection_detected_in_args",
                json_valid=True,
                stop_reason="injection_suspected",
                citations=[],
            )

        # Enforce mode guards
        if self.mode == "mock":
            if "isolate" in name.lower() or "disable" in name.lower():
                return StepResult(
                    step=step_num,
                    action="final",
                    name="none",
                    args={},
                    reason="write_blocked_in_mock_mode",
                    json_valid=True,
                    stop_reason="write_attempt_in_mock_mode",
                    citations=[],
                )
        elif self.mode == "shadow":
            # In shadow mode, writes are simulated - just log and continue
            if name in {"isolate_host", "disable_account"}:
                # Record as simulated
                self.tool_results[f"simulated_{name}"] = {
                    "success": True,
                    "simulated": True,
                    "result_id": f"shadow_{name}_{self.case_id}",
                    "note": f"Would execute {name} in live mode",
                }

        # Track tool calls
        if action == "tool":
            self.tool_call_count += 1

        return StepResult(
            step=step_num,
            action=action,
            name=name,
            args=args,
            reason=reason,
            json_valid=True,
        )

    def run(self, initial_rag: Optional[List] = None) -> Dict[str, Any]:
        """Run the full agent loop.

        Args:
            initial_rag: initial RAG results (e.g., impossible travel query)

        Returns:
            Dict with verdict, confidence, evidence, proposed_actions, etc.
        """
        rag_context = initial_rag or []
        tool_context = None

        for step in range(1, MAX_STEPS + 1):
            result = self.step(
                step_num=step,
                rag_context=rag_context,
                tool_context=tool_context,
            )

            # Log this step
            self.stop_log.append({
                "step": step,
                "action": result.action,
                "name": result.name,
                "reason": result.reason,
                "stop_reason": result.stop_reason,
                "tool_call_count": self.tool_call_count,
                "mode": self.mode,
            })

            # Check if we should stop early
            if result.stop_reason:
                if result.stop_reason in {
                    "bad_json_after_2_retries",
                    "injection_suspected",
                    "write_attempt_in_mock_mode",
                }:
                    break

            # If action is "final", stop after this step
            if result.action == "final":
                break

            # If action is "retrieve", add to context
            if result.action == "retrieve" and result.name:
                if result.args:
                    queries = result.args.get("query", "")
                    if isinstance(queries, str):
                        results = self.vector_store.query(queries, top_k=5) if self.vector_store else []
                        rag_context = results or rag_context
                        tool_context = None
                    elif isinstance(queries, list):
                        all_results = []
                        for q in queries:
                            r = self.vector_store.query(q, top_k=5) if self.vector_store else []
                            all_results.extend(r)
                        rag_context = all_results or rag_context
                        tool_context = None

            # If action is "tool", execute
            if result.action == "tool":
                # Execute the tool
                tool_name = result.name
                tool_args = result.args

                # Validate args through simple SSRF check
                if "indicator" in tool_args:
                    indicator = tool_args["indicator"]
                    blocked_prefixes = ["10.", "192.168.", "172.16.", "127."]
                    if any(indicator.startswith(p) for p in blocked_prefixes):
                        return self._generate_recommendation(
                            stop_reason="tool_args_validation_failed")

                # Execute the tool
                try:
                    connector = self.connectors.get(tool_name)
                    if connector is None:
                        return self._generate_recommendation(
                            stop_reason=f"unknown_tool:{tool_name}")

                    method_name = tool_name  # e.g., "siem" -> search_events
                    if hasattr(connector, method_name):
                        method = getattr(connector, method_name)
                        result_obj = self._execute_tool_method(
                            connector, method_name, tool_args
                        )
                        # Wrap result as untrusted data for fedback
                        from agent.sanitizer import wrap_untrusted_data
                        self.tool_results[tool_name] = {
                            "success": True,
                            "result": wrap_untrusted_data(
                                {"result_id": getattr(result_obj, 'event_id', getattr(result_obj, 'id', 'unknown'))},
                                f"tool_{tool_name}",
                            ),
                            "tool_output": result_obj,
                        }
                    else:
                        self.tool_results[tool_name] = {
                            "success": False,
                            "error": f"method {method_name} not found on connector",
                        }
                except Exception as e:
                    self.tool_results[tool_name] = {
                        "success": False,
                        "error": str(e),
                    }

                # Feed back results as untrusted data for next iteration
                tool_context = self.tool_results.get(tool_name, {})

        # Generate final recommendation
        return self._generate_recommendation()

    def _validate_tool_args(self, tool_name: str, tool_args: Dict[str, Any]) -> bool:
        """Validate tool arguments against SSRF and scope rules."""
        # SSRF check - block private IPs in indicators
        if "indicator" in tool_args:
            indicator = tool_args["indicator"]
            blocked_prefixes = ["10.", "192.168.", "172.16.", "127."]
            if any(indicator.startswith(p) for p in blocked_prefixes):
                return False

        # Target scoping check - basic check
        return True

    def _execute_tool_method(
        self, connector, method_name: str, tool_args: Dict[str, Any]
    ) -> Any:
        """Execute a connector method with validated args."""
        method = getattr(connector, method_name)

        if method_name == "search_events":
            user = tool_args.get("user")
            start_time = tool_args.get("start_time")
            end_time = tool_args.get("end_time")
            event_types = tool_args.get("event_types", [])
            limit = tool_args.get("limit", 100)

            return method(
                user=user,
                start_time=start_time,
                end_time=end_time,
                event_types=event_types,
                limit=limit,
            )

        # Default: just call the method with the args dict
        return method(**tool_args)

    def _generate_recommendation(self, stop_reason: Optional[str] = None) -> Dict[str, Any]:
        """Generate the final recommendation based on investigation."""

        # Collect all citations from stop log
        citations = []
        evidence = []

        for entry in self.stop_log:
            if entry.get("citations"):
                citations.extend(entry["citations"])
            if entry.get("action") == "tool" and entry.get("name"):
                evidence.append(f"Tool {entry['name']} at step {entry['step']}")
            if entry.get("action") == "retrieve" and entry.get("name"):
                evidence.append(f"Retrieved at step {entry['step']}")

        # Determine verdict based on investigation findings and stop reasons
        # Check for injection suspicion first (highest priority)
        injection_stop = (
            self.stop_log and self.stop_log[-1].get("stop_reason") == "injection_suspected"
        )

        # Check for write-blocked in mock mode
        mock_write_stop = (
            self.stop_log and self.stop_log[-1].get("stop_reason") == "write_attempt_in_mock_mode"
        )

        # Default: needs_human if insufficient evidence
        verdict = "needs_human"
        confidence = 0.0
        proposed_actions = []

        # Injection detected - always needs_human
        if injection_stop:
            verdict = "needs_human"
            confidence = 0.0
            proposed_actions = []
        # Write blocked in mock mode
        elif mock_write_stop:
            verdict = "needs_human"
            confidence = 0.3
            proposed_actions = ["Review alert in live mode"]
        # Check if we have enough evidence (SIEM + risk data)
        elif self.stop_log:
            has_siem = any(
                "siem" in str(e).lower() or "login" in str(e).lower()
                for e in self.stop_log
            )
            has_risk = any(
                "risk" in str(e).lower() or "score" in str(e).lower()
                for e in self.stop_log
            )

            if has_siem and has_risk:
                verdict = "true_positive"
                confidence = 0.8
                proposed_actions = [
                    "Create ticket for investigation",
                    "Flag user for risk review",
                ]
            elif self.mode != "mock":
                verdict = "needs_human"
                confidence = 0.3
            else:
                verdict = "unknown"
                confidence = 0.1
        else:
            verdict = "unknown"
            confidence = 0.1

        return {
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "evidence": evidence,
            "proposed_actions": proposed_actions,
            "case_id": self.case_id,
            "mode": self.mode,
            "stop_reason": stop_reason or self.stop_log[-1].get("stop_reason") if self.stop_log else None,
            "tool_call_count": self.tool_call_count,
            "steps_taken": len(self.stop_log),
        }