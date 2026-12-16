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
