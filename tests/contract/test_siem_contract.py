"""SIEM connector contract test.

Tests the SIEM port: search_events(params) -> list[NormalizedEvent]
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import NormalizedEvent


class TestSIEMContract:
    """Contract test suite for the SIEM connector port."""

    @pytest.fixture(params=["siem"], scope="function")
    def adapter(self, request, all_adapters):
        """SIEM adapter - only runs when siem adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "siem")

    def test_search_events_returns_normalized_events(self, adapter):
        """search_events should return a list of NormalizedEvent objects."""
        results = adapter.search_events(limit=10)
        assert isinstance(results, list), f"Expected list, got {type(results)}"
        for event in results:
            assert isinstance(event, NormalizedEvent), \
                f"Expected NormalizedEvent, got {type(event)}"

    def test_search_events_has_result_id_for_citations(self, adapter):
        """Every returned event should have a reference for audit."""
        results = adapter.search_events(limit=5)
        for event in results:
            assert hasattr(event, 'raw_ref'), \
                "Event missing raw_ref for audit citation"