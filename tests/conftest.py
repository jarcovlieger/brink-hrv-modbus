"""Fixtures for the Brink HRV Modbus integration tests."""

from collections.abc import Generator
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from modbus_connection.mock import MockModbusConnection, MockModbusUnit

from custom_components.brink_ventilation.const import DEVICE_ID

pytest_plugins = "pytest_homeassistant_custom_component"


class ReopenableMockModbusConnection(MockModbusConnection):
    """An in-memory connection that can be opened again after it was closed.

    A real connection is closed for good once the last user releases it, after
    which Home Assistant builds a new one. Reusing this one lets a test keep
    configuring the same device, e.g. from a config flow into entry setup.
    """

    async def close(self) -> None:
        """Drop the link without closing the connection for good."""
        await self.disconnect()


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Make custom_components discoverable in every test."""
    yield


@pytest.fixture
def modbus_connection() -> ReopenableMockModbusConnection:
    """The in-memory connection every shared Modbus connection opens on."""
    return ReopenableMockModbusConnection()


@pytest.fixture(autouse=True)
def mock_shared_modbus_connection(
    modbus_connection: ReopenableMockModbusConnection,
) -> Generator[MagicMock]:
    """Let Home Assistant's shared Modbus connections run on the mock."""
    with patch(
        "homeassistant.components.modbus.connection.ModbusConnection",
        return_value=modbus_connection,
    ) as connection_cls:
        yield connection_cls


@pytest.fixture
def brink_unit(modbus_connection: ReopenableMockModbusConnection) -> MockModbusUnit:
    """The in-memory Modbus unit of the HRV."""
    return modbus_connection.for_unit(DEVICE_ID)


@pytest.fixture
def entity_registry_enabled_by_default() -> Generator[None]:
    """Set up entities that are disabled by default as enabled."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        return_value=True,
        new_callable=PropertyMock,
    ):
        yield
