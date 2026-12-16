from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory

from ..entity import BrinkEntity


class SignalOutputBinarySensor(BrinkEntity, BinarySensorEntity):
    """Signal Output Active binary sensor (register 4090)

    On while the signal output carries 24 V. The "Signal Output" select
    (6170) sets what switches it.
    """

    _attr_name = "Signal Output Active"
    _subsystem = "peripherals"
    _attr_icon = "mdi:export"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_signal_output_active"

    @property
    def is_on(self):
        """Return True while the output carries 24 V."""
        value = self.device.peripherals.signal_output
        return None if value is None else value == 1
