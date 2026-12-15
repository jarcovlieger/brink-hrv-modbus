"""Tests for the select platform."""

from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration


async def test_bypass_mode_select_reports_current_option(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[6100] = 2

    await async_setup_integration(hass)

    state = hass.states.get("select.brink_hrv_modbus_bypass_mode")
    assert state is not None
    assert state.state == "Open"
    assert state.attributes["options"] == ["Automatic", "Closed", "Open"]


async def test_bypass_mode_select_writes_chosen_option(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.brink_hrv_modbus_bypass_mode", "option": "Closed"},
        blocking=True,
    )

    assert brink_unit.holding[6100] == 1
    assert hass.states.get("select.brink_hrv_modbus_bypass_mode").state == "Closed"


async def test_signal_output_select_shows_new_option_before_unit_commits(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    # The unit still reads back the old value right after the write.
    brink_unit.on_write(lambda event: brink_unit.holding.update({6170: 0}))

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.brink_hrv_modbus_signal_output", "option": "Error Status"},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert hass.states.get("select.brink_hrv_modbus_signal_output").state == "Error Status"


async def test_selects_show_unknown_for_a_value_without_option(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[6100] = 9
    brink_unit.holding[6170] = 9

    await async_setup_integration(hass)

    assert hass.states.get("select.brink_hrv_modbus_bypass_mode").state == "unknown"
    assert hass.states.get("select.brink_hrv_modbus_signal_output").state == "unknown"
