from .binary_sensors.filter_status_binary_sensor import FilterStatusBinarySensor
from .binary_sensors.signal_output_binary_sensor import SignalOutputBinarySensor

# Entities read from the coordinator; it polls the unit, so no limit is needed.
PARALLEL_UPDATES = 0

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    
    async_add_entities([
        FilterStatusBinarySensor(coordinator, entry.entry_id),
        SignalOutputBinarySensor(coordinator, entry.entry_id),
    ])


