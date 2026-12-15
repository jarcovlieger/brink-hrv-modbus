"""Platform for select integration."""

from __future__ import annotations

from .selects.signal_output_select import BrinkSignalOutputSelect
from .selects.bypass_mode_select import BrinkBypassModeSelect

# Every action writes to the same Modbus unit: run them one at a time.
PARALLEL_UPDATES = 1

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        BrinkSignalOutputSelect(coordinator, entry.entry_id),
        BrinkBypassModeSelect(coordinator, entry.entry_id),
        ])
