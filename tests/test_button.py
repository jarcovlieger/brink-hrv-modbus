"""Tests for the button platform."""

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from modbus_connection import ModbusConnectionError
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


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_reset_appliance_button_writes_reset_register(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    assert 8011 not in brink_unit.holding

    await hass.services.async_call(
        "button",
        "press",
        {ATTR_ENTITY_ID: "button.brink_hrv_modbus_reset_appliance"},
        blocking=True,
    )

    assert brink_unit.holding[8011] == 1


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_reset_appliance_button_raises_when_write_fails(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    brink_unit.fail_write(8011, ModbusConnectionError("no response"))

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "button",
            "press",
            {ATTR_ENTITY_ID: "button.brink_hrv_modbus_reset_appliance"},
            blocking=True,
        )


async def test_reset_appliance_button_is_disabled_by_default(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)

    entry = er.async_get(hass).async_get("button.brink_hrv_modbus_reset_appliance")
    assert entry is not None
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
