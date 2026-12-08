from __future__ import annotations
from typing import Protocol, Optional
from agent.models import EndpointStatus


class EndpointConnector(Protocol):
    """Port for endpoint status and isolation operations."""

    def get_status(self, host: str) -> EndpointStatus:
        """Return the current status of an endpoint host.

        The host identifier is validated against SSRF rules (only public
        IPs, valid hostnames, or hashes are accepted; private/loopback/
        link-local/metadata addresses are blocked).
        """
        ...

    def isolate_host(self, host: str) -> Dict[str, Any]:
        """Isolate a host from the network.

        This is a WRITE_HIGH operation. The caller must have explicit
        approval via the approval gate. Returns a dict with at minimum:
        - success: bool
        - method: how the host was isolated (e.g., "firewall_rule", "endpoint_agent")
        - result_id: citation for audit log
        """
        ...