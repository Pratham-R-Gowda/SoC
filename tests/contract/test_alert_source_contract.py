"""Alert Source connector contract test.

Tests the Alert Source port: fetch(since) -> list[NormalizedEvent], ack(alert_id) -> bool
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import NormalizedEvent


class TestAlertSourceContract:
    """Contract test suite for the Alert Source connector port."""

    @pytest.fixture(params=["alert_source"], scope="function")
    def adapter(self, request, all_adapters):
        """Alert source adapter - only runs when alert_source adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "alert_source")

    def test_fetch_returns_normalized_events(self, adapter):
        """fetch should return a list of NormalizedEvent objects."""
        results = adapter.fetch()
        assert isinstance(results, list), \
            f"Expected list, got {type(results)}"
        for event in results:
            assert isinstance(event, NormalizedEvent), \
                f"Expected NormalizedEvent, got {type(event)}"

    def test_fetch_returns_events_with_raw_ref(self, adapter):
        """Fetched events should have raw_ref for audit."""
        results = adapter.fetch()
        for event in results:
            assert hasattr(event, 'raw_ref'), \
                "Event missing raw_ref for audit citation"

    def test_ack_returns_bool(self, adapter):
        """ack should return True if acknowledgement accepted."""
        results = adapter.fetch()
        if results:
            alert_id = results[0].event_id
            result = adapter.ack(alert_id)
            assert isinstance(result, bool), \
                f"Expected bool, got {type(result)}"