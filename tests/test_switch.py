"""Tests for the switch platform."""

from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration


async def test_bypass_boost_switch_reports_on_state(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[6104] = 1

    await async_setup_integration(hass)

    state = hass.states.get("switch.brink_hrv_modbus_bypass_boost")
    assert state is not None
    assert state.state == "on"


async def test_bypass_boost_switch_turn_on_writes_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)

    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": "switch.brink_hrv_modbus_bypass_boost"},
        blocking=True,
    )

    assert brink_unit.holding[6104] == 1
    assert hass.states.get("switch.brink_hrv_modbus_bypass_boost").state == "on"


async def test_bypass_boost_switch_turn_off_writes_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[6104] = 1
    await async_setup_integration(hass)

    await hass.services.async_call(
        "switch",
        "turn_off",
        {"entity_id": "switch.brink_hrv_modbus_bypass_boost"},
        blocking=True,
    )

    assert brink_unit.holding[6104] == 0
    assert hass.states.get("switch.brink_hrv_modbus_bypass_boost").state == "off"


async def test_standby_switch(hass: HomeAssistant, brink_unit: MockModbusUnit) -> None:
    await async_setup_integration(hass)
    entity_id = "switch.brink_hrv_modbus_standby"

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": entity_id}, blocking=True
    )
    assert brink_unit.holding[8003] == 1
    assert hass.states.get(entity_id).state == "on"

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": entity_id}, blocking=True
    )
    assert brink_unit.holding[8003] == 2
    assert hass.states.get(entity_id).state == "off"
