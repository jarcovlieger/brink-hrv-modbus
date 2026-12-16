from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import REVOLUTIONS_PER_MINUTE, EntityCategory

from ..entity import BrinkEntity


class ExhaustFanSpeedSensor(BrinkEntity, SensorEntity):
    """Exhaust Fan Speed Sensor (register 4044)"""

    _attr_name = "Exhaust Fan Speed"
    _subsystem = "fans"
    _attr_icon = "mdi:fan"
    _attr_native_unit_of_measurement = REVOLUTIONS_PER_MINUTE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_exhaust_fan_speed"

    @property
    def native_value(self):
        return self.device.fans.exhaust_fan_speed
