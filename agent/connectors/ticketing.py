from __future__ import annotations
from typing import Protocol, Optional
from agent.models import Ticket


class TicketingConnector(Protocol):
    """Port for ticketing system operations."""

    def create_ticket(self, case: str, title: str, severity: str = "medium",
                      assigned_to: Optional[str] = None) -> Ticket:
        """Create a new ticket/case in the ticketing system.

        This is a WRITE_LOW operation. The agent may propose ticket creation,
        but final execution requires human approval.
        Returns a Ticket object with id and url for citation.
        """
        ...

    def add_comment(self, ticket_id: str, comment: str,
                    author: str = "agent") -> Dict[str, Any]:
        """Add a comment to an existing ticket.

        This is a WRITE_LOW operation. Comment text is sanitized through
        the untrusted_data wrapper before submission.
        Returns a dict with at minimum:
        - success: bool
        - ticket_url: URL to the ticket
        - result_id: citation for audit log
        """
        ...