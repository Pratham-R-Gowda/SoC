"""Identity connector contract test.

Tests the Identity port: get_user_risk(user) -> UserRisk, disable_account(user) -> dict
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import UserRisk


class TestIdentityContract:
    """Contract test suite for the Identity connector port."""

    @pytest.fixture(params=["identity"], scope="function")
    def adapter(self, request, all_adapters):
        """Identity adapter - only runs when identity adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "identity")

    def test_get_user_risk_returns_user_risk(self, adapter):
        """get_user_risk should return a UserRisk object."""
        result = adapter.get_user_risk("testuser")
        assert isinstance(result, UserRisk), \
            f"Expected UserRisk, got {type(result)}"
        assert 0 <= result.score <= 100, \
            f"Score must be 0-100, got {result.score}"

    def test_get_user_risk_has_source_system(self, adapter):
        """UserRisk should carry source_system for audit."""
        result = adapter.get_user_risk("testuser")
        assert result.source_system, \
            "UserRisk missing source_system"

    def test_disable_account_returns_dict_with_result_id(self, adapter):
        """disable_account should return a dict with result_id for audit."""
        result = adapter.disable_account("testuser")
        assert isinstance(result, dict), \
            f"Expected dict, got {type(result)}"
        assert "result_id" in result, \
            "disable_account result missing result_id for audit"