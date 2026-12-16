"""Tests for the fan platform."""

from typing import Any

import pytest
from homeassistant.components.fan import ATTR_PERCENTAGE, ATTR_PRESET_MODE
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration

FAN = "fan.brink_hrv_modbus_ventilation"


@pytest.mark.parametrize(
    ("position", "state", "percentage", "preset_mode"),
    [
        pytest.param(0, STATE_OFF, 0, "holiday", id="holiday"),
        pytest.param(1, STATE_ON, 33, "low", id="low"),
        pytest.param(2, STATE_ON, 66, "medium", id="medium"),
        pytest.param(3, STATE_ON, 100, "high", id="high"),
        # A position the integration does not know still shows a state.
        pytest.param(7, STATE_ON, 0, "holiday", id="unknown"),
    ],
)
async def test_fan_reports_switch_position(
    hass: HomeAssistant,
    brink_unit: MockModbusUnit,
    position: int,
    state: str,
    percentage: int,
    preset_mode: str,
) -> None:
    brink_unit.holding[8001] = position

    await async_setup_integration(hass)

    fan = hass.states.get(FAN)
    assert fan is not None
    assert fan.state == state
    assert fan.attributes[ATTR_PERCENTAGE] == percentage
    assert fan.attributes[ATTR_PRESET_MODE] == preset_mode
    assert fan.attributes["preset_modes"] == ["holiday", "low", "medium", "high"]


@pytest.mark.parametrize(
    ("service", "data", "position"),
    [
        pytest.param("set_percentage", {ATTR_PERCENTAGE: 0}, 0, id="percentage-0"),
        pytest.param("set_percentage", {ATTR_PERCENTAGE: 20}, 1, id="percentage-20"),
        pytest.param("set_percentage", {ATTR_PERCENTAGE: 50}, 2, id="percentage-50"),
        pytest.param("set_percentage", {ATTR_PERCENTAGE: 100}, 3, id="percentage-100"),
        pytest.param("set_preset_mode", {ATTR_PRESET_MODE: "high"}, 3, id="preset"),
        pytest.param("turn_on", {ATTR_PERCENTAGE: 66}, 2, id="on-percentage"),
        pytest.param("turn_on", {ATTR_PRESET_MODE: "low"}, 1, id="on-preset"),
        pytest.param("turn_off", {}, 0, id="off"),
    ],
)
async def test_fan_action_writes_switch_position(
    hass: HomeAssistant,
    brink_unit: MockModbusUnit,
    service: str,
    data: dict[str, Any],
    position: int,
) -> None:
    brink_unit.holding[8001] = 2
    await async_setup_integration(hass)

    await hass.services.async_call(
        "fan", service, {ATTR_ENTITY_ID: FAN, **data}, blocking=True
    )

    # Switch control mode is set, so the unit follows the position register.
    assert brink_unit.holding[8000] == 1
    assert brink_unit.holding[8001] == position


async def test_fan_turn_on_restores_last_position(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)

    for service, data in (
        ("set_preset_mode", {ATTR_PRESET_MODE: "high"}),
        ("turn_off", {}),
        ("turn_on", {}),
    ):
        await hass.services.async_call(
            "fan", service, {ATTR_ENTITY_ID: FAN, **data}, blocking=True
        )

    assert brink_unit.holding[8001] == 3


async def test_fan_turn_on_defaults_to_low(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)

    await hass.services.async_call(
        "fan", "turn_on", {ATTR_ENTITY_ID: FAN}, blocking=True
    )

    assert brink_unit.holding[8001] == 1
