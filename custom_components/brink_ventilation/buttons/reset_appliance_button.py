"""
Button entity to reset the Brink HRV (Modbus register 8011).
"""
from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory

from ..entity import BrinkEntity


class ResetApplianceButton(BrinkEntity, ButtonEntity):
    """Reset Appliance Button

    Disabled by default: the documentation calls it an "appliance reset"
    without saying what it resets, so it should be a deliberate choice.
    """

    _attr_has_entity_name = True
    _attr_name = "Reset Appliance"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{entry_id}_reset_appliance"

    async def async_press(self) -> None:
        """Handle the button press to reset the unit."""
        await self.coordinator.reset_appliance()
