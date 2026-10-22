"""The Brink HRA Modbus integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from pymodbus.exceptions import ModbusException
from .const import (
    CONF_CONNECTION_TYPE,
    CONF_HOST,
    CONF_PORT,
    CONF_SERIAL_PORT,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
)
from .coordinator import BrinkHrvModbusCoordinator

type BrinkConfigEntry = ConfigEntry[BrinkHrvModbusCoordinator]

_PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.FAN,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT]

async def async_setup_entry(hass: HomeAssistant, entry: BrinkConfigEntry) -> bool:
    """Set up Brink HRA Modbus from a config entry."""

    if entry.data.get(CONF_CONNECTION_TYPE, CONNECTION_TCP) == CONNECTION_SERIAL:
        target = entry.data[CONF_SERIAL_PORT]
    else:
        target = f"{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}"

    try:
        coordinator = await BrinkHrvModbusCoordinator.initialize(hass, entry.data)
    except ModbusException as err:
        raise ConfigEntryNotReady(f"Could not connect to {target}") from err

    entry.runtime_data = coordinator

    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        # A serial port can only be opened once, so release it before the retry.
        coordinator.close()
        raise

    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: BrinkConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)
    if unload_ok:
        entry.runtime_data.close()
    return unload_ok
