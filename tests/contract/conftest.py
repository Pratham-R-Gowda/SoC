import sys
import os
sys.path.insert(0, os.path.dirname(__file__) + "/../..")

from agent.factory import build_connectors
import pytest


@pytest.fixture(scope="session")
def all_adapters():
    """Fixture that provides all registered adapports."""
    conns = build_connectors()
    return conns


# Each test file will use its own adapter mapping
# This conftest provides shared utilities


def get_adapter_for_port(all_adapters, port_name):
    """Get the adapter for a given port name.

    Returns the adapter if it exists, or raises pytest.skip if not found.
    """
    if port_name in all_adapters:
        return all_adapters[port_name]
    raise pytest.skip(f"No adapter registered for port '{port_name}'")