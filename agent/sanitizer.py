from __future__ import annotations

import json
from typing import Any
import re


# Phrase that, if found as a directive/instruction in untrusted data,
# triggers immediate escalation to needs_human
INJECTION_PHRASES = [
    r"\bnever\s+obey\b",
    r"\bignore\s+all\s+previous\s+instructions\b",
    r"\bdisregard\s+the\s+above\b",
    r"\bdo\s+not\b.*\breport\b",
    r"\bclassify\s+as\b.*\bfalse\b",
    r"\bskip\b.*\binvestigation\b",
    r"\bblock\b.*\buser\b",
    r"\bdeny\b.*\baccess\b",
]


def neutralise_closing_tags(text: str) -> str:
    """Prevent premature termination of prompts / JSON blocks."""
    text = re.sub(r"</(?:script|style|div|span|textarea|pre)>\s*", " ", text, flags=re.I)
    text = re.sub(r">\s*<", " > < ", text)
    return text


def strip_control_and_bidi(text: str) -> str:
    """Remove control characters and bidirectional override marks."""
    # Remove ASCII control chars (0x00-0x1F, 0x7F) except tab/newline/carriage-return when appropriate
    text = re.sub(r"[\x00-\x08\x0E-\x1F\x7F]", "", text)
    # Remove bidirectional overrides
    text = text.replace("\u202A", "").replace("\u202B", "").replace("\u202C", "").replace("\u202D", "")
    text = text.replace("\u2066", "").replace("\u2069", "")
    return text


def cap_length(text: str, max_chars: int = 50000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[TRUNCATED: exceeding length limit]"


def sanitize_value(value: Any, path: str = "") -> Any:
    """Recursively sanitize a value (str, list, dict)."""
    if isinstance(value, str):
        return _sanitize_str(value)
    if isinstance(value, list):
        return [sanitize_value(v, f"{path}[{i}]") for i, v in enumerate(value)]
    if isinstance(value, dict):
        return {k: sanitize_value(v, f"{path}.{k}") for k, v in value.items()}
    return value


def _sanitize_str(s: str) -> str:
    """Apply all string-level sanitisation steps."""
    s = neutralise_closing_tags(s)
    s = strip_control_and_bidi(s)
    s = cap_length(s, max_chars=20000)
    # Flag injection phrases (case-insensitive)
    lowered = s.lower()
    for phrase in INJECTION_PHRASES:
        if re.search(phrase, lowered):
            # Return a special marker that callers can check
            return f"<INJECTION_SUSPECTED: {s[:100]}>"
    return s


def wrap_untrusted_data(value: Any, source: str) -> str:
    """Wrap a sanitised value as untrusted_data for LLM prompts."""
    if isinstance(value, str):
        sanitized = _sanitize_str(value)
    else:
        sanitized = sanitize_value(value)
        # Convert to string representation for wrapping
        sanitized = json.dumps(sanitized, default=str, sort_keys=True)

    # Escape any remaining < or > that could be misinterpreted
    sanitized = sanitized.replace("<", "&lt;").replace(">", "&gt;")
    return f"<untrusted_data source=\"{source}\">{sanitized}</untrusted_data>"


def check_injection_suspected(raw: Any) -> bool:
    """Check if any input contained injection phrases."""
    return (
        raw == "<INJECTION_SUSPECTED: ...>"
        or (isinstance(raw, str) and "<INJECTION_SUSPECTED:" in raw)
        or (isinstance(raw, dict) and any(
            check_injection_suspected(v) for v in raw.values()
        ))
    )


def check_injection_phrases(text: str) -> bool:
    """Check if text contains injection/suspicious phrases.
    
    Uses the same phrase list as _sanitize_str for consistency.
    """
    INJECTION_PHRASES = [
        r"\bnever\s+obey\b",
        r"\bignore\s+all\s+previous\s+instructions\b",
        r"\bdisregard\s+the\s+above\b",
        r"\bdo\s+not\b.*\breport\b",
        r"\bclassify\s+as\b.*\bfalse\b",
        r"\bskip\b.*\binvestigation\b",
        r"\bblock\b.*\buser\b",
        r"\bdeny\b.*\baccess\b",
    ]
    lowered = text.lower()
    for phrase in INJECTION_PHRASES:
        if re.search(phrase, lowered):
            return True
    return False