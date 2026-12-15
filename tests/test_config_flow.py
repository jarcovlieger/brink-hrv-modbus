"""Tests for the config flow."""

from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.components.modbus.connection import (
    async_get_connection_info,
    async_get_unit,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.selector import SerialPortSelector
from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusError,
    ModbusSerialParams,
    ModbusTcpParams,
)
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.brink_ventilation.const import (
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_HOST,
    CONF_PARITY,
    CONF_PORT,
    CONF_SERIAL_PORT,
    CONF_STOPBITS,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
    DEVICE_ID,
    DOMAIN,
)

from .conftest import ReopenableMockModbusConnection

if TYPE_CHECKING:
    from collections.abc import Generator

USER_INPUT = {CONF_HOST: "192.168.1.50", CONF_PORT: 502}
TCP_DATA = {CONF_CONNECTION_TYPE: CONNECTION_TCP, **USER_INPUT}

SERIAL_INPUT = {
    CONF_SERIAL_PORT: "/dev/ttyUSB0",
    CONF_BAUDRATE: "19200",
    CONF_BYTESIZE: "8",
    CONF_PARITY: "E",
    CONF_STOPBITS: "1",
}
SERIAL_DATA = {
    CONF_CONNECTION_TYPE: CONNECTION_SERIAL,
    CONF_SERIAL_PORT: "/dev/ttyUSB0",
    CONF_BAUDRATE: 19200,
    CONF_BYTESIZE: 8,
    CONF_PARITY: "E",
    CONF_STOPBITS: 1,
}


@pytest.fixture(autouse=True)
def mock_scan_serial_ports() -> Generator[AsyncMock]:
    """Mock the USB serial port scan; it finds nothing unless a test sets ports."""
    with patch(
        "custom_components.brink_ventilation.config_flow.async_scan_serial_ports",
        new=AsyncMock(return_value=[]),
    ) as mock_scan:
        yield mock_scan


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Keep the created entry from being set up, which would connect again."""
    with patch(
        "custom_components.brink_ventilation.async_setup_entry",
        new=AsyncMock(return_value=True),
    ) as mock_setup:
        yield mock_setup


def _serial_port_default(result: dict[str, Any]) -> str | None:
    """Return the serial_port default the form shows, or None without one."""
    for key in result["data_schema"].schema:
        if key == CONF_SERIAL_PORT:
            return key.default() if callable(key.default) else None
    pytest.fail("serial_port is not in the form")


async def _start_flow(hass, connection_type):
    """Start the user flow and pick a connection type from the menu."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": connection_type}
    )


async def test_user_flow_offers_tcp_and_serial(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == [CONNECTION_TCP, CONNECTION_SERIAL]


@pytest.mark.usefixtures("mock_setup_entry")
async def test_tcp_flow_creates_entry_on_successful_connection(
    hass: HomeAssistant, mock_shared_modbus_connection: MagicMock
) -> None:
    result = await _start_flow(hass, CONNECTION_TCP)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == TCP_DATA
    mock_shared_modbus_connection.assert_called_once_with(
        ModbusTcpParams(host="192.168.1.50", port=502)
    )


@pytest.mark.parametrize(
    ("connection_type", "user_input", "expected_data"),
    [
        pytest.param(CONNECTION_TCP, USER_INPUT, TCP_DATA, id="tcp"),
        pytest.param(CONNECTION_SERIAL, SERIAL_INPUT, SERIAL_DATA, id="serial"),
    ],
)
@pytest.mark.parametrize(
    "error",
    [
        # The link is dead: the first request raises.
        pytest.param(ModbusConnectionError("no answer"), id="no-link"),
        # The unit is reached but rejects every request, so no sub-system reads.
        pytest.param(IllegalDataAddressError(), id="no-sub-system"),
    ],
)
@pytest.mark.usefixtures("mock_setup_entry")
async def test_flow_recovers_after_hrv_did_not_answer(
    hass: HomeAssistant,
    mock_shared_modbus_connection: MagicMock,
    modbus_connection: ReopenableMockModbusConnection,
    connection_type: str,
    user_input: dict[str, Any],
    expected_data: dict[str, Any],
    error: ModbusError,
) -> None:
    # Every attempt opens a new connection: the first one reaches a silent HRV.
    silent_connection = ReopenableMockModbusConnection()
    silent_connection.for_unit(DEVICE_ID).fail_requests(error)
    mock_shared_modbus_connection.return_value = silent_connection

    result = await _start_flow(hass, connection_type)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    # The connection is released, so the user can try again or use the port.
    assert async_get_connection_info(hass) == []

    # The HRV answers on the next attempt.
    mock_shared_modbus_connection.return_value = modbus_connection
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == expected_data


@pytest.mark.usefixtures("mock_setup_entry")
async def test_serial_flow_recovers_after_port_in_use_with_other_settings(
    hass: HomeAssistant,
) -> None:
    other_integration = MockConfigEntry(domain="other_modbus_device")
    other_integration.add_to_hass(hass)
    async_get_unit(
        hass, other_integration, ModbusSerialParams(device="/dev/ttyUSB0"), 1
    )

    result = await _start_flow(hass, CONNECTION_SERIAL)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], SERIAL_INPUT
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    # The user picks the port the HRV is actually on.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**SERIAL_INPUT, CONF_SERIAL_PORT: "/dev/ttyUSB1"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {**SERIAL_DATA, CONF_SERIAL_PORT: "/dev/ttyUSB1"}


async def test_tcp_flow_aborts_on_duplicate_host_without_connecting(
    hass: HomeAssistant, mock_shared_modbus_connection: MagicMock
) -> None:
    MockConfigEntry(domain=DOMAIN, data=USER_INPUT).add_to_hass(hass)

    result = await _start_flow(hass, CONNECTION_TCP)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    mock_shared_modbus_connection.assert_not_called()


@pytest.mark.parametrize(
    "port",
    [
        pytest.param("/dev/ttyUSB0", id="local"),
        # A Home Assistant Connect AUX-2 port is just another serial_port value.
        pytest.param("esphome-hass://aux2/uart0", id="proxied"),
    ],
)
@pytest.mark.usefixtures("mock_setup_entry")
async def test_serial_flow_creates_entry_on_successful_connection(
    hass: HomeAssistant, mock_shared_modbus_connection: MagicMock, port: str
) -> None:
    result = await _start_flow(hass, CONNECTION_SERIAL)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**SERIAL_INPUT, CONF_SERIAL_PORT: port}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {**SERIAL_DATA, CONF_SERIAL_PORT: port}
    mock_shared_modbus_connection.assert_called_once_with(
        ModbusSerialParams(device=port, baudrate=19200, bytesize=8, parity="E", stopbits=1)
    )


async def test_serial_flow_uses_serial_port_selector(hass: HomeAssistant) -> None:
    """Home Assistant's own selector lists known ports, including proxied ones."""
    result = await _start_flow(hass, CONNECTION_SERIAL)

    selector = result["data_schema"].schema[CONF_SERIAL_PORT]
    assert isinstance(selector, SerialPortSelector)


async def test_serial_flow_aborts_on_duplicate_port_without_connecting(
    hass: HomeAssistant, mock_shared_modbus_connection: MagicMock
) -> None:
    MockConfigEntry(domain=DOMAIN, data=SERIAL_DATA).add_to_hass(hass)

    result = await _start_flow(hass, CONNECTION_SERIAL)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], SERIAL_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    mock_shared_modbus_connection.assert_not_called()


@pytest.mark.parametrize(
    ("detected", "configured", "expected"),
    [
        pytest.param(
            ["/dev/serial/by-id/usb-1a86_USB2.0-Serial-if00-port0", "/dev/ttyACM0"],
            [],
            "/dev/serial/by-id/usb-1a86_USB2.0-Serial-if00-port0",
            id="first_detected",
        ),
        pytest.param(
            ["/dev/ttyUSB0", "/dev/ttyACM0"],
            ["/dev/ttyUSB0"],
            "/dev/ttyACM0",
            id="skips_configured",
        ),
        pytest.param(["/dev/ttyUSB0"], ["/dev/ttyUSB0"], None, id="all_configured"),
        pytest.param([], [], None, id="none_detected"),
    ],
)
async def test_serial_flow_defaults_to_first_free_port(
    hass,
    mock_scan_serial_ports: AsyncMock,
    detected: list[str],
    configured: list[str],
    expected: str | None,
):
    for device in configured:
        MockConfigEntry(
            domain=DOMAIN, data={**SERIAL_DATA, CONF_SERIAL_PORT: device}
        ).add_to_hass(hass)
    mock_scan_serial_ports.return_value = [MagicMock(device=d) for d in detected]

    result = await _start_flow(hass, CONNECTION_SERIAL)

    assert _serial_port_default(result) == expected




async def test_serial_flow_keeps_entered_port_after_error(
    hass: HomeAssistant,
    mock_scan_serial_ports: AsyncMock,
    brink_unit: MockModbusUnit,
) -> None:
    mock_scan_serial_ports.return_value = [MagicMock(device="/dev/ttyACM0")]
    brink_unit.fail_requests(ModbusConnectionError("no answer"))

    result = await _start_flow(hass, CONNECTION_SERIAL)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], SERIAL_INPUT
    )

    assert result["errors"] == {"base": "cannot_connect"}
    assert _serial_port_default(result) == "/dev/ttyUSB0"
