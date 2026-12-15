"""Tests for integration setup."""

from unittest.mock import MagicMock

import pytest
from homeassistant.components.modbus.connection import async_get_connection_info
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from modbus_connection import ModbusConnectionError, ModbusSerialParams, ModbusTcpParams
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
    DOMAIN,
)

USER_INPUT = {CONF_HOST: "192.168.1.50", CONF_PORT: 502}

SERIAL_ENTRY_DATA = {
    CONF_CONNECTION_TYPE: CONNECTION_SERIAL,
    CONF_SERIAL_PORT: "/dev/ttyUSB0",
    CONF_BAUDRATE: 19200,
    CONF_BYTESIZE: 8,
    CONF_PARITY: "E",
    CONF_STOPBITS: 1,
}


async def test_setup_entry_succeeds_when_device_is_reachable(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    brink_unit.input[4036] = 215

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    state = hass.states.get("sensor.brink_hrv_modbus_supply_temperature")
    assert state.state == "21.5"

    # One entity per platform, to guard against a platform silently failing
    # to find the coordinator (e.g. during the runtime_data migration).
    for entity_id in (
        "sensor.brink_hrv_modbus_supply_temperature",
        "fan.brink_hrv_modbus_ventilation",
        "binary_sensor.brink_hrv_modbus_filter_status",
        "button.brink_hrv_modbus_reset_filter_warning",
        "number.brink_hrv_modbus_days_before_filter_warning",
        "switch.brink_hrv_modbus_standby",
        "select.brink_hrv_modbus_signal_output",
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state != "unavailable"


@pytest.mark.parametrize(
    ("data", "params"),
    [
        pytest.param(
            USER_INPUT, ModbusTcpParams(host="192.168.1.50", port=502), id="tcp"
        ),
        pytest.param(
            SERIAL_ENTRY_DATA,
            ModbusSerialParams(
                device="/dev/ttyUSB0", baudrate=19200, bytesize=8, parity="E", stopbits=1
            ),
            id="serial",
        ),
    ],
)
async def test_setup_entry_connects_with_entry_settings(
    hass: HomeAssistant,
    mock_shared_modbus_connection: MagicMock,
    data: dict,
    params: ModbusTcpParams | ModbusSerialParams,
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=data)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    mock_shared_modbus_connection.assert_called_once_with(params)


async def test_setup_entry_retries_and_releases_connection_when_unreachable(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=SERIAL_ENTRY_DATA)
    entry.add_to_hass(hass)
    brink_unit.fail_requests(ModbusConnectionError("could not open serial port"))

    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY
    # Released, so another entry or the retry can open the serial port.
    assert async_get_connection_info(hass) == []


async def test_setup_entry_retries_when_port_is_in_use_with_other_settings(
    hass: HomeAssistant,
) -> None:
    first = MockConfigEntry(domain=DOMAIN, data=SERIAL_ENTRY_DATA)
    first.add_to_hass(hass)
    assert await hass.config_entries.async_setup(first.entry_id)
    await hass.async_block_till_done()

    second = MockConfigEntry(
        domain=DOMAIN, data={**SERIAL_ENTRY_DATA, CONF_BAUDRATE: 9600}
    )
    second.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()

    assert second.state is ConfigEntryState.SETUP_RETRY


async def test_unload_entry_releases_the_connection(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=SERIAL_ENTRY_DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(async_get_connection_info(hass)) == 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED
    assert async_get_connection_info(hass) == []
