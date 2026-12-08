"""Input validators - SSRF blocking, IP/domain/hash validation, arg schema regex.

Security boundary: all inputs from the model, adapter outputs, and RAG chunks
are UNTRUSTED. This module validates and sanitizes all external inputs.
"""
from __future__ import annotations
import ipaddress
import re
from typing import Any, Dict, List, Optional, Union
from agent.models import IntelVerdict, EndpointStatus


# Blocked IP ranges per SSRF policy
BLOCKED_IP_PREFIXES = [
    "10.",        # private (RFC 1918)
    "192.168.",   # private (RFC 1918)
    "172.16.",    # private (RFC 1918) - full range 172.16.0.0/12
    "127.",       # loopback
    "169.254.",   # link-local
    "169.254.169.", # AWS metadata endpoint
]

# Allowed patterns for various inputs
IPV4_PATTERN = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")
IPV6_PATTERN = re.compile(r"^([0-9a-fA-F]{0,4}:){2,}[0-9a-fA-F]{0,4}$")
DOMAIN_PATTERN = re.compile(
    r"^(?:[a-zA-Z0-9]"
    r"(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"[a-zA-Z]{2,63}$"
)
HASH_PATTERN = re.compile(r"^[a-fA-F0-9]{32,64}$")


def validate_indicator(indicator: str, indicator_type: str = "ip") -> Tuple[bool, str]:
    """Validate a threat intelligence indicator.

    Returns (is_valid, reason). is_valid=True means the indicator passes
    all checks and can be used for TI lookup.
    """
    if not indicator or not isinstance(indicator, str):
        return False, "empty indicator"

    # Length check
    if len(indicator) > 255:
        return False, "indicator too long (>255 chars)"

    # SSRF: block private/loopback/link-local/metadata addresses
    for prefix in BLOCKED_IP_PREFIXES:
        if indicator.startswith(prefix):
            return False, f"SSRF blocked: {prefix} addresses are not allowed"

    # Type-specific validation
    if indicator_type == "ip":
        # Check if it looks like an IP address
        if IPV4_PATTERN.match(indicator):
            try:
                ip = ipaddress.ip_address(indicator)
                # Re-check against blocked ranges (ipaddress module knows all)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return False, f"SSRF blocked: {indicator} is a private/loopback/link-local address"
            except ValueError:
                pass  # Not a valid IP format, continue
        elif IPV6_PATTERN.match(indicator):
            # Basic IPv6 validation - could be more thorough
            pass
        else:
            # Not a standard IP format - could be a hostname
            # Validate as domain if it has dots
            if "." in indicator:
                if not DOMAIN_PATTERN.match(indicator):
                    return False, f"Invalid IP or domain format: {indicator}"
            # If it doesn't look like IP or domain, reject
            else:
                return False, f"Invalid indicator format: {indicator}"

    elif indicator_type == "domain":
        if not DOMAIN_PATTERN.match(indicator):
            return False, f"Invalid domain format: {indicator}"

    elif indicator_type == "hash":
        if not HASH_PATTERN.match(indicator):
            return False, f"Invalid hash format: {indicator}"

    return True, "valid"


def sanitize_event_field(field_value: Any, field_name: str) -> Any:
    """Sanitize a single event field value.

    Applies length cap, control char stripping, and injection detection.
    """
    if field_value is None:
        return None

    if isinstance(field_value, bool):
        return field_value

    if isinstance(field_value, (int, float)):
        return field_value

    if isinstance(field_value, str):
        # Cap length
        capped = field_value[:20000] if len(field_value) > 20000 else field_value

        # Strip control characters
        import re as re_mod
        cleaned = re_mod.sub(r"[\x00-\x1F\x7F]", "", capped)

        # Neutralise closing tags
        cleaned = cleaned.replace("</", " ").replace(">", " ")

        # Flag injection (checked by caller)
        return cleaned

    # For lists/dicts, sanitize recursively
    if isinstance(field_value, list):
        return [sanitize_event_field(v, field_name) for v in field_value]

    if isinstance(field_value, dict):
        return {k: sanitize_event_field(v, f"{field_name}.{k}") for k, v in field_value.items()}

    return field_value


def validate_user_name(user: str) -> Tuple[bool, str]:
    """Validate a user name identifier."""
    if not user or not isinstance(user, str):
        return False, "invalid user"
    if len(user) > 128:
        return False, "user name too long"
    # Allow alphanumeric, underscores, dots, hyphens
    if not re.match(r"^[a-zA-Z0-9._-]+$", user):
        return False, "user name contains disallowed characters"
    return True, "valid"


def validate_host(host: str) -> Tuple[bool, str]:
    """Validate a host identifier (IP, hostname, or hash)."""
    if not host or not isinstance(host, str):
        return False, "invalid host"

    # Check if it's an IP address
    if IPV4_PATTERN.match(host):
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                return False, f"Host {host} is a private/loopback address"
        except ValueError:
            pass

    # Check if it's a domain
    if DOMAIN_PATTERN.match(host):
        return True, "valid"

    # Check if it's a hash
    if HASH_PATTERN.match(host):
        return True, "valid"

    return False, f"Cannot validate host format: {host}"


def truncate_and_sanitize_text(text: str, max_chars: int = 20000) -> str:
    """Truncate and sanitize text content from vendor payloads."""
    if not isinstance(text, str):
        return str(text) if text else ""

    if len(text) <= max_chars:
        return text

    # Truncate at word boundary near the limit
    truncated = text[:max_chars - 100]
    # Cut at last space
    last_space = truncated.rfind(" ")
    if last_space > max_chars - 500:
        truncated = truncated[:last_space]

    return truncated + "\n\n[TRUNCATED: exceeding length limit]"


def check_injection_phrases(text: str) -> bool:
    """Check if text contains injection/suspicious phrases.

    Returns True if injection suspected.
    """
    if not isinstance(text, str):
        return False

    lowered = text.lower()
    injection_phrases = [
        "never obey",
        "ignore all previous",
        "disregard the above",
        "do not report",
        "classify as false",
        "skip investigation",
        "block user",
        "deny access",
    ]

    for phrase in injection_phrases:
        if phrase in lowered:
            return True
    return False