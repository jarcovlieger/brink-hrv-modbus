from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from ..entity import BrinkEntity


class Ntc2TemperatureSensor(BrinkEntity, SensorEntity):
    """NTC2 Temperature Sensor (register 4082)

    The temperature at the unit's NTC2 input. What it measures depends on
    the unit and what is wired to it, so the sensor is disabled by default.
    """

    _attr_name = "NTC2 Temperature"
    _subsystem = "peripherals"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_ntc2_temperature"

    @property
    def native_value(self):
        return self.device.peripherals.ntc2_temperature
