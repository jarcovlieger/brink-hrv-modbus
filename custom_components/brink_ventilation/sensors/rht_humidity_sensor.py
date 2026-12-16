from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE

from ..entity import BrinkEntity


class RhtHumiditySensor(BrinkEntity, SensorEntity):
    """RHT Humidity Sensor (register 4083)

    The relative humidity of the optional RHT sensor. Disabled by default,
    since most units have none.
    """

    _attr_name = "RHT Humidity"
    _subsystem = "peripherals"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_device_class = SensorDeviceClass.HUMIDITY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_rht_humidity"

    @property
    def native_value(self):
        return self.device.peripherals.rht_humidity
