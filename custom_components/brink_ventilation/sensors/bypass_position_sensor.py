from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory

from ..entity import BrinkEntity


class BypassPositionSensor(BrinkEntity, SensorEntity):
    """Bypass Position Sensor (register 4051)

    The position of the bypass valve in steps from its zero point. The
    documentation gives no range, so the raw step count is shown.
    """

    _attr_name = "Bypass Position"
    _subsystem = "bypass"
    _attr_icon = "mdi:valve"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False  # do not call update()

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_bypass_position"

    @property
    def native_value(self):
        return self.device.bypass.position
