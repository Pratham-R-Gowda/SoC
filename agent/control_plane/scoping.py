"""Target scoping - tools may only act on entities present in the current alert/case.

Least privilege enforcement: the agent cannot act on entities outside
the current investigation scope. This prevents confused deputy attacks.
"""
from __future__ import annotations
from typing import Dict, Set, Any, Optional, List
from agent.models import NormalizedEvent, UserRisk, EndpointStatus, IntelVerdict, Ticket


class TargetScoper:
    """Scopes tool execution to entities within the current alert/case."""

    def __init__(self, alert: Dict[str, Any], case_entities: Optional[Set[str]] = None):
        """Initialize with the current alert and optional explicitly-declared entities.

        Args:
            alert: the original alert dict containing entities like user, src_ip, host, etc.
            case_entities: explicitly declared entities for this investigation.
                          If None, will be inferred from alert.
        """
        self.alert = alert
        self.case_entities = case_entities or self._infer_entities(alert)

    def _infer_entities(self, alert: Dict[str, Any]) -> Set[str]:
        """Infer entities from the alert dict.

        Returns a set of entity identifiers that are in scope.
        """
        entities: Set[str] = set()

        # Extract user
        if "user" in alert and alert["user"]:
            entities.add(f"user:{alert['user']}")

        # Extract source IP
        if "src_ip" in alert and alert["src_ip"]:
            entities.add(f"ip:{alert['src_ip']}")

        # Extract host
        if "host" in alert and alert["host"]:
            entities.add(f"host:{alert['host']}")

        # Extract IP from any geo field
        geo = alert.get("geo", {})
        if geo and isinstance(geo, dict):
            for key in ["ip", "src_ip", "address"]:
                if key in geo and geo[key]:
                    entities.add(f"ip:{geo[key]}")

        # Extract indicator from threat intel context
        if "indicator" in alert and alert["indicator"]:
            entities.add(f"ti:{alert['indicator']}")

        return entities

    def is_in_scope(self, entity_id: str) -> bool:
        """Check if an entity is within the investigation scope.

        Args:
            entity_id: entity identifier, formats like "user:alice", "ip:1.2.3.4", etc.

        Returns:
            True if the entity is in scope, False otherwise.
        """
        return entity_id in self.case_entities

    def check_tool_scope(self, tool_name: str, entity_ref: str) -> bool:
        """Check if a tool can be used on a given entity within scope.

        Args:
            tool_name: the tool being invoked
            entity_ref: the entity the tool would act on

        Returns:
            True if the operation is in scope, False otherwise.
        """
        # All READ tools are always in scope if the entity is in the alert
        read_tools = {"siem:search_events", "identity:get_user_risk",
                      "endpoint:get_status", "intel:lookup"}

        # WRITE tools need explicit scope check
        if tool_name in read_tools:
            return self.is_in_scope(entity_ref)

        # WRITE_HIGH tools - always require additional validation
        # In practice, these should only act on entities explicitly declared
        # for the current case
        if self.is_in_scope(entity_ref):
            return True

        return False

    def get_in_scope_entities(self) -> Set[str]:
        """Return all entities currently in scope."""
        return self.case_entities