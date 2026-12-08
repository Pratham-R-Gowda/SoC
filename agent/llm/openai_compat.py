from __future__ import annotations

import os
import json
import time
from typing import Any, Dict, List, Optional

import httpx

from agent.llm.base import LLMClient


class OpenAILLMClient:
    """Client that talks to an OpenAI-compatible chat endpoint.

    Uses these env vars (or pydantic-settings equivalents):
    - LLM_BASE_URL: e.g. https://api.openai.com/v1 or a local proxy
    - LLM_MODEL: e.g. nvidia/nemotron-3.5-lightning
    - LLM_API_KEY: secret; never logged
    """

    def __init__(self, base_url: str | None = None, model: str | None = None, api_key: str | None = None) -> None:
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "") or ""
        self.model = model or os.getenv("LLM_MODEL", "nvidia/nemotron-3.5-lightning")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self._client = httpx.Client(timeout=30.0)

    def chat(self, messages: List[Dict[str, Any]], temperature: float = 0.0) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if self.api_key:
            self._client.headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.base_url.rstrip('/')}/chat/completions"
        resp = self._client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def supports_function_calling(self) -> bool:
        return True

    def get_model_name(self) -> str:
        return self.model