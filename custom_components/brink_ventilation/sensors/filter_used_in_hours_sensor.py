from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import (
    UnitOfTime
) 

from .total_sensor import BrinkTotalSensor

class FilterUsedInHoursSensor(BrinkTotalSensor):
    """Filter Used in Hours Sensor"""

    _attr_name = "Filter Used in Hours"
    _subsystem = "filter"
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_should_poll = False  # do not call update()
   
    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_filter_used_in_hours"  

    def _read_value(self):
        return self.device.filter.used_hours