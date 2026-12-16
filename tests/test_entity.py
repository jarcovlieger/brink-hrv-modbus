"""Tests for the device the entities belong to."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from modbus_connection import IllegalDataAddressError
from modbus_connection.mock import MockModbusUnit

from custom_components.brink_ventilation.const import DOMAIN

from .common import async_setup_integration


async def test_device_shows_versions_and_serial_number(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4000] = [0x5301, 0x0103, 1, 0x0101]
    brink_unit.input[4010] = [0x1234, 0x5678, 0x9012]

    entry = await async_setup_integration(hass)

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert device.manufacturer == "Brink"
    assert device.sw_version == "S1.01.03.0001"
    assert device.hw_version == "1.1"
    assert device.serial_number == "123456789012"


async def test_device_without_identity_registers(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.fail_read(4000, IllegalDataAddressError(), register_type="input")

    entry = await async_setup_integration(hass)

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert device.sw_version is None
    assert device.hw_version is None
    assert device.serial_number is None
