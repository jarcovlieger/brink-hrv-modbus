"""The Brink HRA Modbus integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.components.modbus import async_get_unit
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from modbus_connection import ModbusSerialParams, ModbusTcpParams

from .const import (
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_HOST,
    CONF_PARITY,
    CONF_PORT,
    CONF_SERIAL_PORT,
    CONF_STOPBITS,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
    DEVICE_ID,
)
from .coordinator import BrinkHrvModbusCoordinator
from .lib.brink import Brink

type BrinkConfigEntry = ConfigEntry[BrinkHrvModbusCoordinator]

_PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.FAN,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT]


def create_modbus_params(
    data: Mapping[str, Any],
) -> ModbusSerialParams | ModbusTcpParams:
    """Create the Modbus connection parameters from config entry data."""
    # Entries created before RTU support have no connection type and are TCP.
    if data.get(CONF_CONNECTION_TYPE, CONNECTION_TCP) == CONNECTION_SERIAL:
        return ModbusSerialParams(
            device=data[CONF_SERIAL_PORT],
            baudrate=data[CONF_BAUDRATE],
            bytesize=data[CONF_BYTESIZE],
            parity=data[CONF_PARITY],
            stopbits=data[CONF_STOPBITS],
        )
    return ModbusTcpParams(host=data[CONF_HOST], port=data[CONF_PORT])


async def async_setup_entry(hass: HomeAssistant, entry: BrinkConfigEntry) -> bool:
    """Set up Brink HRA Modbus from a config entry."""
    try:
        # The shared connection is released when the entry unloads or fails setup.
        unit = async_get_unit(hass, entry, create_modbus_params(entry.data), DEVICE_ID)
    except HomeAssistantError as err:
        # The port is in use with other serial settings, which may still change.
        raise ConfigEntryNotReady(
            translation_domain=err.translation_domain,
            translation_key=err.translation_key,
            translation_placeholders=err.translation_placeholders,
        ) from err

    coordinator = BrinkHrvModbusCoordinator(hass, entry, Brink(unit))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: BrinkConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)
