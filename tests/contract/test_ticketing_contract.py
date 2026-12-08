"""Ticketing connector contract test.

Tests the Ticketing port: create_ticket(case, title, severity, assigned_to) -> Ticket,
add_comment(ticket_id, comment, author) -> dict
Parametrized over registered adapters that implement this port.
"""
import pytest
from agent.models import Ticket


class TestTicketingContract:
    """Contract test suite for the Ticketing connector port."""

    @pytest.fixture(params=["ticketing"], scope="function")
    def adapter(self, request, all_adapters):
        """Ticketing adapter - only runs when ticketing adapter is registered."""
        from tests.contract.conftest import get_adapter_for_port
        return get_adapter_for_port(all_adapters, "ticketing")

    def test_create_ticket_returns_ticket(self, adapter):
        """create_ticket should return a Ticket object."""
        result = adapter.create_ticket("test case", "Test Ticket")
        assert isinstance(result, Ticket), \
            f"Expected Ticket, got {type(result)}"
        assert result.id, \
            "Ticket missing id"
        assert result.url, \
            "Ticket missing url"
        assert result.status in ("open", "closed", "resolved"), \
            f"Invalid ticket status: {result.status}"

    def test_create_ticket_has_required_fields(self, adapter):
        """Ticket should have id and url populated."""
        result = adapter.create_ticket("test case", "Test Ticket")
        assert len(result.id) > 0, "Ticket id should not be empty"
        assert result.url.startswith("http"), \
            f"Ticket url should start with http, got {result.url}"

    def test_add_comment_returns_dict_with_result_id(self, adapter):
        """add_comment should return a dict with result_id for audit."""
        result = adapter.add_comment("TKT-1000", "Test comment", "agent")
        assert isinstance(result, dict), \
            f"Expected dict, got {type(result)}"
        assert "result_id" in result, \
            "add_comment result missing result_id for audit"
        assert "ticket_url" in result, \
            "add_comment result missing ticket_url"