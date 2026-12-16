from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from ..entity import BrinkEntity

TYPES = {
    0: "Initializing",
    1: "Constant Flow",
    2: "Constant PWM",
    3: "Off",
    4: "Error",
    5: "Mass Balance",
    6: "Standby",
}


class FanControlTypeSensor(BrinkEntity, SensorEntity):
    """Fan Control Type Sensor (register 4021)

    The method the unit uses to control the fans.
    """

    _attr_name = "Fan Control Type"
    _subsystem = "fans"
    _attr_icon = "mdi:tune-variant"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*TYPES.values(), "Unknown"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_fan_control_type"

    @property
    def native_value(self):
        control_type = self.device.fans.control_type
        return None if control_type is None else TYPES.get(control_type, "Unknown")
