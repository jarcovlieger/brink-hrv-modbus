from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from ..entity import BrinkEntity


class Ntc1TemperatureSensor(BrinkEntity, SensorEntity):
    """NTC1 Temperature Sensor (register 4081)

    The temperature at the unit's NTC1 input. What it measures depends on
    the unit and what is wired to it, so the sensor is disabled by default.
    """

    _attr_name = "NTC1 Temperature"
    _subsystem = "peripherals"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_ntc1_temperature"

    @property
    def native_value(self):
        return self.device.peripherals.ntc1_temperature
