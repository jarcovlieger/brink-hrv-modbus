"""Platform for button integration."""

from __future__ import annotations

from .buttons.reset_filter_warning_button import ResetFilterWarningButton
from .buttons.reset_appliance_button import ResetApplianceButton

# Every action writes to the same Modbus unit: run them one at a time.
PARALLEL_UPDATES = 1

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        ResetFilterWarningButton(coordinator, entry.entry_id),
        ResetApplianceButton(coordinator, entry.entry_id),
        ])
