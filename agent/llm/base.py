from __future__ import annotations
from typing import Protocol, Optional, Any, Dict, List
import json


class LLMClient(Protocol):
    """Protocol for LLM clients used by the agent loop."""

    def chat(self, messages: List[Dict[str, Any]], temperature: float = 0.0) -> str:
        """Return raw LLM response text.

        Each step the model receives a system prompt + conversation history
        and must return exactly one JSON object:
        {"action":"tool"|"retrieve"|"final","name","args","reason"}
        """
        ...

    def supports_function_calling(self) -> bool:
        """Whether this client supports function calling natively."""
        ...

    def get_model_name(self) -> str:
        """Return the model name being used."""
        ...