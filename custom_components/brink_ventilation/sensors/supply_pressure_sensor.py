from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfPressure

from ..entity import BrinkEntity


class SupplyPressureSensor(BrinkEntity, SensorEntity):
    """Supply Pressure Sensor (register 4023)

    The air pressure the supply fan works against, in pascal.
    """

    _attr_name = "Supply Pressure"
    _subsystem = "fans"
    _attr_native_unit_of_measurement = UnitOfPressure.PA
    _attr_device_class = SensorDeviceClass.PRESSURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_supply_pressure"

    @property
    def native_value(self):
        return self.device.fans.supply_pressure
