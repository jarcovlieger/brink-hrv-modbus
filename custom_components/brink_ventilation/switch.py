"""Platform for switch integration."""

from __future__ import annotations

from .switches.standby_switch import BrinkStandbySwitch
from .switches.bypass_boost_switch import BrinkBypassBoostSwitch

# Every action writes to the same Modbus unit: run them one at a time.
PARALLEL_UPDATES = 1

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        BrinkStandbySwitch(coordinator, entry.entry_id),
        BrinkBypassBoostSwitch(coordinator, entry.entry_id),
        ])
