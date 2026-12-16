from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory

from ..entity import BrinkEntity


class ExhaustMassFlowSensor(BrinkEntity, SensorEntity):
    """Exhaust Mass Flow Sensor (register 4043)

    Home Assistant has no device class for a mass flow, so it has none.
    """

    _attr_name = "Exhaust Mass Flow"
    _subsystem = "fans"
    _attr_icon = "mdi:weight"
    _attr_native_unit_of_measurement = "kg/h"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_exhaust_mass_flow"

    @property
    def native_value(self):
        return self.device.fans.exhaust_mass_flow
