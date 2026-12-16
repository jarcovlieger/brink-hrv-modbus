from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..entity import BrinkEntity

MODES = {
    0: "Holiday",
    1: "Low",
    2: "Normal",
    3: "High",
    4: "Auto",
}


class VentilationModeSensor(BrinkEntity, SensorEntity):
    """Ventilation Mode Sensor (register 4022)

    The ventilation level the unit runs at, whatever set it: the switch,
    Modbus, a CO2 sensor or the display.
    """

    _attr_name = "Ventilation Mode"
    _subsystem = "fans"
    _attr_icon = "mdi:fan-auto"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*MODES.values(), "Unknown"]
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_ventilation_mode"

    @property
    def native_value(self):
        mode = self.device.fans.ventilation_mode
        return None if mode is None else MODES.get(mode, "Unknown")
