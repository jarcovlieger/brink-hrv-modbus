from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..entity import BrinkEntity

POSITIONS = {
    0: "Holiday",
    1: "Low",
    2: "Normal",
    3: "High",
    255: "Invalid",
}


class FlowSwitchPositionSensor(BrinkEntity, SensorEntity):
    """Flow Switch Position Sensor (register 4080)

    The position of the 4-position switch wired to the unit. The fan entity
    shows what Home Assistant asked for; this shows the switch on the wall.
    "Invalid" means more than one contact is closed.
    """

    _attr_name = "Flow Switch Position"
    _subsystem = "peripherals"
    _attr_icon = "mdi:light-switch"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*POSITIONS.values(), "Unknown"]
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_flow_switch_position"

    @property
    def native_value(self):
        position = self.device.peripherals.switch_position
        return None if position is None else POSITIONS.get(position, "Unknown")
