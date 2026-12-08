from __future__ import annotations
import importlib
import os
import yaml
from typing import Dict, Type, Any, get_type_hints

from agent.connectors.siem import SIEMConnector
from agent.connectors.identity import IdentityConnector
from agent.connectors.endpoint import EndpointConnector
from agent.connectors.intel import ThreatIntelConnector
from agent.connectors.ticketing import TicketingConnector
from agent.connectors.alert_source import AlertSource


# Import all adapter modules from adapters/ so factory can discover them
ADAPTER_MODULES = [
    "agent.adapters.mock.siem_mock",
    "agent.adapters.mock.identity_mock",
    "agent.adapters.mock.endpoint_mock",
    "agent.adapters.mock.intel_mock",
    "agent.adapters.mock.ticketing_mock",
    "agent.adapters.mock.alert_source_mock",
]


def _import_adapter_modules() -> None:
    """Import all adapter modules so they can be registered."""
    for mod_path in ADAPTER_MODULES:
        importlib.import_module(mod_path)


def _load_config(config_path: str = "config/connectors.yaml") -> Dict[str, Any]:
    """Load connectors.yaml config."""
    if not os.path.exists(config_path):
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}


def _check_protocol(obj, protocol_class) -> bool:
    """Check if object implements protocol by verifying required methods."""
    # Get the protocol's required methods from __declaredMethods__ or known signatures
    required_methods = {
        SIEMConnector: ["search_events"],
        IdentityConnector: ["get_user_risk", "disable_account"],
        EndpointConnector: ["get_status", "isolate_host"],
        ThreatIntelConnector: ["lookup"],
        TicketingConnector: ["create_ticket", "add_comment"],
        AlertSource: ["fetch", "ack"],
    }
    needed = required_methods.get(protocol_class, [])
    for method in needed:
        if not hasattr(obj, method):
            return False
    return True


def build_connectors(config_path: str = "config/connectors.yaml") -> Dict[str, Any]:
    """Build connector instances from config.

    Reads config/connectors.yaml which maps capability names to adapter class paths.
    Validates that each configured adapter's required secrets are present.
    Raises ValueError with a clear message if a required secret is missing.

    Returns dict with keys: "siem", "identity", "endpoint", "intel", "ticketing", "alert_source"
    each mapping to the instantiated adapter object.
    """
    _import_adapter_modules()
    config = _load_config(config_path)

    # Determine mode early
    mode = config.get("MODE", "mock") if config else "mock"

    result: Dict[str, Any] = {}

    # Map capability -> config key -> expected adapter class prefix
    capability_map = {
        "siem": ("siem", SIEMConnector),
        "identity": ("identity", IdentityConnector),
        "endpoint": ("endpoint", EndpointConnector),
        "intel": ("intel", ThreatIntelConnector),
        "ticketing": ("ticketing", TicketingConnector),
        "alert_source": ("alert_source", AlertSource),
    }

    for cap_name, (config_key, protocol) in capability_map.items():
        # In mock mode, default to mock adapter if config missing or skip secrets
        if config_key not in config:
            if mode == "mock":
                from agent.adapters.mock import (
                    siem_mock,
                    identity_mock,
                    endpoint_mock,
                    intel_mock,
                    ticketing_mock,
                    alert_source_mock,
                )
                adapters = {
                    "siem": siem_mock.SIEMMock(),
                    "identity": identity_mock.IdentityMock(),
                    "endpoint": endpoint_mock.EndpointMock(),
                    "intel": intel_mock.IntelMock(),
                    "ticketing": ticketing_mock.TicketingMock(),
                    "alert_source": alert_source_mock.AlertSourceMock(),
                }
                result[cap_name] = adapters[cap_name]
                continue
            raise ValueError(f"Missing config key '{config_key}' for capability '{cap_name}'")

        class_path = config[config_key]
        try:
            module_name, class_name = class_path.rsplit(".", 1)
            module = importlib.import_module(module_name)
            adapter_class = getattr(module, class_name)
            adapter = adapter_class()
        except (ImportError, AttributeError, ValueError) as e:
            raise ValueError(f"Cannot load adapter '{class_path}' for capability '{cap_name}': {e}")

        # Validate that the adapter implements the protocol (method presence check)
        if not _check_protocol(adapter, protocol):
            raise TypeError(
                f"Adapter '{class_path}' for '{cap_name}' does not implement "
                f"required methods of {protocol.__name__}"
            )

        # Check for required secret env vars configured in connectors.yaml
        # Only check in non-mock modes
        if mode != "mock":
            secret_config = config.get(f"{config_key}_secrets", {})
            for env_var in secret_config.get("required_env", []):
                if not env_var or not env_var.strip():
                    continue
                val = os.getenv(env_var)
                if val is None or val.strip() == "":
                    raise ValueError(
                        f"Missing required environment variable '{env_var}' "
                        f"for adapter '{class_path}' (capability '{cap_name}')"
                    )

        result[cap_name] = adapter

    return result