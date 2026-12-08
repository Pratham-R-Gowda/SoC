from __future__ import annotations

import json
from typing import Any, Dict, List

from agent.llm.base import LLMClient


class FakeLLM:
    """Deterministic fake LLM for tests and mock mode.

    Returns predetermined JSON responses so the agent loop can be exercised
    without any external dependency.
    """

    def __init__(self, responses: Optional[List[Dict[str, Any]]] = None) -> None:
        """responses is a list of JSON dicts returned in order per chat() call."""
        self._responses = responses or []
        self._index = 0

    def chat(self, messages: List[Dict[str, Any]], temperature: float = 0.0) -> str:
        if self._index < len(self._responses):
            resp = self._responses[self._index]
            self._index += 1
            return json.dumps(resp)
        # Default fallback when no more responses planned
        return json.dumps({
            "action": "final",
            "name": "none",
            "args": {},
            "reason": "no more planned responses",
        })

    def supports_function_calling(self) -> bool:
        return False

    def get_model_name(self) -> str:
        return "fake/nop"