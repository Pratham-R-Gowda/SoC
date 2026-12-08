"""Endpoint connector contract test.

Tests the Endpoint port: get_status(host) -> EndpointStatus, isolate_host(host) -> dict
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import EndpointStatus


class TestEndpointContract:
    """Contract test suite for the Endpoint connector port."""

    @pytest.fixture(params=["endpoint"], scope="function")
    def adapter(self, request, all_adapters):
        """Endpoint adapter - only runs when endpoint adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "endpoint")

    def test_get_status_returns_endpoint_status(self, adapter):
        """get_status should return an EndpointStatus object."""
        result = adapter.get_status("1.2.3.4")
        assert isinstance(result, EndpointStatus), \
            f"Expected EndpointStatus, got {type(result)}"
        assert isinstance(result.host, str), \
            f"EndpointStatus host should be str, got {type(result.host)}"

    def test_get_status_online_flag(self, adapter):
        """EndpointStatus should have online flag."""
        result = adapter.get_status("1.2.3.4")
        assert isinstance(result.online, bool), \
            f"online should be bool, got {type(result.online)}"

    def test_isolate_host_returns_dict_with_result_id(self, adapter):
        """isolate_host should return a dict with result_id for audit."""
        result = adapter.isolate_host("1.2.3.4")
        assert isinstance(result, dict), \
            f"Expected dict, got {type(result)}"
        assert "result_id" in result, \
            "isolate_host result missing result_id for audit"