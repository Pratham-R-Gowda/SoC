"""Threat Intelligence connector contract test.

Tests the Intel port: lookup(indicator, type="ip") -> IntelVerdict
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import IntelVerdict


class TestIntelContract:
    """Contract test suite for the Threat Intelligence connector port."""

    @pytest.fixture(params=["intel"], scope="function")
    def adapter(self, request, all_adapters):
        """Intel adapter - only runs when intel adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "intel")

    def test_lookup_returns_intel_verdict(self, adapter):
        """lookup should return an IntelVerdict object."""
        result = adapter.lookup("8.8.8.8", "ip")
        assert isinstance(result, IntelVerdict), \
            f"Expected IntelVerdict, got {type(result)}"
        assert result.indicator == "8.8.8.8", \
            f"Expected indicator 8.8.8.8, got {result.indicator}"
        assert 0.0 <= result.confidence <= 1.0, \
            f"Confidence must be 0.0-1.0, got {result.confidence}"

    def test_lookup_has_source_system(self, adapter):
        """IntelVerdict should carry source_system for audit."""
        result = adapter.lookup("8.8.8.8", "ip")
        assert result.source_system, \
            "IntelVerdict missing source_system"

    def test_lookup_type_validator(self, adapter):
        """Indicator type should be one of the accepted types."""
        result = adapter.lookup("8.8.8.8", "ip")
        assert result.type in ("ip", "domain", "hash"), \
            f"Type must be ip/domain/hash, got {result.type}"