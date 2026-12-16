"""Tests for the diagnostics platform."""

from homeassistant.core import HomeAssistant
from modbus_connection import IllegalDataAddressError
from modbus_connection.mock import MockModbusUnit

from custom_components.brink_ventilation.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .common import async_setup_integration


async def test_diagnostics_return_registers_and_poll_outcome(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4036] = 215
    brink_unit.holding[6120] = 90
    brink_unit.fail_read(4200, IllegalDataAddressError(), register_type="input")
    entry = await async_setup_integration(hass)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["updated"] == sorted(
        [
            "ventilation",
            "fans",
            "bypass",
            "frost",
            "peripherals",
            "filter",
            "totals",
            "bypass_settings",
            "settings",
            "control",
        ]
    )
    assert set(diagnostics["failed"]) == {"co2"}
    assert set(diagnostics["read_errors"]) == {"co2"}
    assert diagnostics["registers"]["input"][4036] == 215
    assert diagnostics["registers"]["holding"][6120] == 90
    assert 4200 not in diagnostics["registers"]["input"]


async def test_diagnostics_snapshot_loads_into_the_mock(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4113] = [1, 2]
    entry = await async_setup_integration(hass)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    brink_unit.input[4113] = [0, 0]
    brink_unit.load_raw(diagnostics["registers"])
    assert brink_unit.input[4113] == 1


async def test_diagnostics_show_versions_without_serial_number(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4000] = [0x5301, 0x0103, 1, 0x0101, 42, 5]
    brink_unit.input[4010] = [0x1234, 0x5678, 0x9012]
    entry = await async_setup_integration(hass)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["identity"] == {
        "software_version": "S1.01.03.0001",
        "hardware_version": "1.1",
        "appliance_type": 42,
        "dipswitch": 5,
    }
    assert "123456789012" not in str(diagnostics)


async def test_diagnostics_without_identity(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.fail_read(4000, IllegalDataAddressError(), register_type="input")
    entry = await async_setup_integration(hass)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["identity"] is None
