"""Tests for the binary sensor platform."""

import pytest
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration


@pytest.mark.parametrize(
    ("raw", "expected"),
    [pytest.param(1, STATE_ON, id="24V"), pytest.param(0, STATE_OFF, id="0V")],
)
async def test_signal_output_active_follows_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit, raw: int, expected: str
) -> None:
    brink_unit.input[4090] = raw

    await async_setup_integration(hass)

    state = hass.states.get("binary_sensor.brink_hrv_modbus_signal_output_active")
    assert state is not None
    assert state.state == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [pytest.param(1, STATE_ON, id="dirty"), pytest.param(0, STATE_OFF, id="clean")],
)
async def test_filter_status_follows_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit, raw: int, expected: str
) -> None:
    brink_unit.input[4100] = raw

    await async_setup_integration(hass)

    state = hass.states.get("binary_sensor.brink_hrv_modbus_filter_status")
    assert state is not None
    assert state.state == expected
