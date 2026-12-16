from homeassistant.components.sensor import SensorStateClass
from homeassistant.const import UnitOfVolumeFlowRate

from .total_sensor import BrinkTotalSensor


class TotalFlowSensor(BrinkTotalSensor):
    """Total Flow Sensor (registers 4118-4119)

    The air flow summed since the unit was put into use, in the unit the
    Brink documentation gives it (m³/h), like the filter's m³/h counter.
    A volume flow rate cannot have a total state class, so the sensor has no
    device class.
    """

    _attr_name = "Total Flow"
    _subsystem = "totals"
    _attr_icon = "mdi:counter"
    _attr_native_unit_of_measurement = UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_total_flow"

    def _read_value(self):
        return self.device.totals.flow
