"""Diagnostics support for the Brink HRV Modbus integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from modbus_connection import ModbusError

from . import BrinkConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BrinkConfigEntry
) -> dict[str, Any]:
    """Return the raw registers and the outcome of the last poll.

    The register map can be loaded into ``MockModbusUnit.load_raw()`` to
    reproduce a unit in a test.
    """
    coordinator = entry.runtime_data
    device = coordinator.device
    report = coordinator.data

    # Read sub-system by sub-system, so one the unit refuses does not hide
    # the registers of the others.
    registers: dict[str, dict[int, int | bool]] = {}
    read_errors: dict[str, str] = {}
    for name in device.ALL:
        try:
            raw = await device.async_read_raw([name])
        except ModbusError as err:
            read_errors[name] = str(err)
            continue
        for space, values in raw.items():
            registers.setdefault(space, {}).update(values)

    # The serial number is left out: a diagnostics file gets shared in issues.
    identity = device.identity
    return {
        "identity": None
        if identity is None
        else {
            "software_version": identity.software_version,
            "hardware_version": identity.hardware_version,
            "appliance_type": identity.appliance_type,
            "dipswitch": identity.dipswitch,
        },
        "updated": sorted(report.updated),
        "failed": {name: str(err) for name, err in sorted(report.failed.items())},
        "registers": {
            space: dict(sorted(values.items()))
            for space, values in sorted(registers.items())
        },
        "read_errors": read_errors,
    }
