from __future__ import annotations

from agent.connectors.ticketing import TicketingConnector
from agent.models import Ticket


class TicketingMock(TicketingConnector):
    """Mock ticketing adapter for development and testing."""

    def __init__(self) -> None:
        self.name = "ticketing_mock"
        self._next_ticket_id = 1000

    def create_ticket(self, case: str, title: str, severity: str = "medium",
                      assigned_to: Optional[str] = None) -> Ticket:
        """Create a mock ticket."""
        ticket_id = f"TKT-{self._next_ticket_id}"
        self._next_ticket_id += 1
        return Ticket(
            id=ticket_id,
            url=f"https://ticketing.example.com/ticket/{ticket_id}",
            status="open",
        )

    def add_comment(self, ticket_id: str, comment: str,
                    author: str = "agent") -> dict:
        """Add a mock comment to a ticket."""
        return {
            "success": True,
            "ticket_url": f"https://ticketing.example.com/ticket/{ticket_id}",
            "result_id": f"mock_comment_{ticket_id}",
            "note": f"Comment added by {author}: {comment[:50]}...",
        }