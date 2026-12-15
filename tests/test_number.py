"""Tests for the number platform."""

import pytest
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration

BYPASS_TEMPERATURE_ENTITIES = [
    ("number.brink_hrv_modbus_bypass_temperature_from_dwelling", 6101, 15.0, 35.0),
    ("number.brink_hrv_modbus_bypass_temperature_from_outside", 6102, 7.0, 15.0),
    ("number.brink_hrv_modbus_bypass_temperature_hysteresis", 6103, 0.0, 5.0),
]


@pytest.mark.parametrize(
    ("entity_id", "address", "min_value", "max_value"), BYPASS_TEMPERATURE_ENTITIES
)
async def test_bypass_temperature_number_reports_value_and_bounds(
    hass: HomeAssistant,
    brink_unit: MockModbusUnit,
    entity_id: str,
    address: int,
    min_value: float,
    max_value: float,
) -> None:
    brink_unit.holding[address] = 25

    await async_setup_integration(hass)

    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == 2.5
    assert state.attributes["min"] == min_value
    assert state.attributes["max"] == max_value
    assert state.attributes["step"] == 0.5
    assert state.attributes["unit_of_measurement"] == "°C"


@pytest.mark.parametrize(
    ("entity_id", "address", "min_value", "_max_value"), BYPASS_TEMPERATURE_ENTITIES
)
async def test_bypass_temperature_number_writes_new_value(
    hass: HomeAssistant,
    brink_unit: MockModbusUnit,
    entity_id: str,
    address: int,
    min_value: float,
    _max_value: float,
) -> None:
    await async_setup_integration(hass)
    value = min_value + 0.5

    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": value}, blocking=True
    )

    assert brink_unit.holding[address] == round(value * 10)
    assert float(hass.states.get(entity_id).state) == value


async def test_filter_warning_days_number(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[6120] = 90
    await async_setup_integration(hass)
    entity_id = "number.brink_hrv_modbus_days_before_filter_warning"
    assert hass.states.get(entity_id).state == "90"

    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": 120}, blocking=True
    )

    assert brink_unit.holding[6120] == 120
