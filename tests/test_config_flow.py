"""Tests for the config flow."""

from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pymodbus.exceptions import ConnectionException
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
    DOMAIN,
)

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


async def test_tcp_flow_creates_entry_on_successful_connection(hass):
    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize",
        new=AsyncMock(return_value=MagicMock()),
    ):
        result = await _start_flow(hass, CONNECTION_TCP)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == TCP_DATA


async def test_tcp_flow_shows_cannot_connect_on_connection_failure(hass):
    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize",
        new=AsyncMock(side_effect=ConnectionException("refused")),
    ):
        result = await _start_flow(hass, CONNECTION_TCP)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_tcp_flow_aborts_on_duplicate_host_without_connecting(hass):
    MockConfigEntry(domain=DOMAIN, data=USER_INPUT).add_to_hass(hass)

    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize",
        new=AsyncMock(),
    ) as mock_initialize:
        result = await _start_flow(hass, CONNECTION_TCP)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    mock_initialize.assert_not_called()


async def test_serial_flow_creates_entry_on_successful_connection(hass):
    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize_serial",
        new=AsyncMock(return_value=MagicMock()),
    ) as mock_initialize:
        result = await _start_flow(hass, CONNECTION_SERIAL)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], SERIAL_INPUT
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == SERIAL_DATA
    mock_initialize.assert_awaited_once_with("/dev/ttyUSB0", 19200, 8, "E", 1, 20)


async def test_serial_flow_shows_cannot_connect_on_connection_failure(hass):
    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize_serial",
        new=AsyncMock(side_effect=ConnectionException("no such port")),
    ):
        result = await _start_flow(hass, CONNECTION_SERIAL)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], SERIAL_INPUT
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_serial_flow_lists_ports_found_by_pyserial(hass):
    class _FakePort:
        device = "/dev/ttyUSB1"

        def __str__(self):
            return "/dev/ttyUSB1 - Fake USB adapter"

    with patch(
        "custom_components.brink_ventilation.config_flow.comports",
        return_value=[_FakePort()],
    ):
        result = await _start_flow(hass, CONNECTION_SERIAL)

    selector = result["data_schema"].schema[CONF_SERIAL_PORT]
    assert {
        "value": "/dev/ttyUSB1",
        "label": "/dev/ttyUSB1 - Fake USB adapter",
    } in selector.config["options"]


async def test_serial_flow_lists_ports_found_only_via_dev_glob(hass):
    """pyserial's sysfs-based scan finds nothing in some containers; fall back to /dev."""

    def fake_glob(pattern):
        return ["/dev/ttyUSB2"] if pattern == "/dev/ttyUSB*" else []

    with (
        patch(
            "custom_components.brink_ventilation.config_flow.comports",
            return_value=[],
        ),
        patch(
            "custom_components.brink_ventilation.config_flow.glob.glob",
            side_effect=fake_glob,
        ),
    ):
        result = await _start_flow(hass, CONNECTION_SERIAL)

    selector = result["data_schema"].schema[CONF_SERIAL_PORT]
    assert {"value": "/dev/ttyUSB2", "label": "/dev/ttyUSB2"} in selector.config["options"]


async def test_serial_flow_aborts_on_duplicate_port_without_connecting(hass):
    MockConfigEntry(domain=DOMAIN, data=SERIAL_DATA).add_to_hass(hass)

    with patch(
        "custom_components.brink_ventilation.config_flow.Brink.initialize_serial",
        new=AsyncMock(),
    ) as mock_initialize:
        result = await _start_flow(hass, CONNECTION_SERIAL)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], SERIAL_INPUT
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    mock_initialize.assert_not_called()
