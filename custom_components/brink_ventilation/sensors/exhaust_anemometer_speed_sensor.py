from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import REVOLUTIONS_PER_MINUTE, EntityCategory

from ..entity import BrinkEntity


class ExhaustAnemometerSpeedSensor(BrinkEntity, SensorEntity):
    """Exhaust Anemometer Speed Sensor (register 4045)"""

    _attr_name = "Exhaust Anemometer Speed"
    _subsystem = "fans"
    _attr_icon = "mdi:windsock"
    _attr_native_unit_of_measurement = REVOLUTIONS_PER_MINUTE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_exhaust_anemometer_speed"

    @property
    def native_value(self):
        return self.device.fans.exhaust_anemometer_speed
