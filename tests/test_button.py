"""Tests for the button platform."""

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusUnit

from .common import async_setup_integration


async def test_reset_filter_warning_button_writes_reset_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4100] = 1  # the filter is dirty
    await async_setup_integration(hass)
    assert 8010 not in brink_unit.holding

    await hass.services.async_call(
        "button",
        "press",
        {ATTR_ENTITY_ID: "button.brink_hrv_modbus_reset_filter_warning"},
        blocking=True,
    )

    assert brink_unit.holding[8010] == 1
