from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, DEFAULT_NAME
from .coordinator import BrinkHrvModbusCoordinator
from .lib.brink import Brink


class BrinkEntity(CoordinatorEntity[BrinkHrvModbusCoordinator]):
    """Base entity for integration.

    An entity that shows a register names its sub-system in ``_subsystem``,
    the ``Brink`` attribute it reads from, and is unavailable while that
    sub-system fails to read. ``None`` means it reads no register.
    """

    _attr_has_entity_name = True
    _subsystem: str | None = None

    def __init__(self, coordinator: BrinkHrvModbusCoordinator, entry_id) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._entry_id = entry_id
        self._unique_device_id = entry_id

    @property
    def device(self) -> Brink:
        """The HRV, holding the values of the last poll."""
        return self.coordinator.device

    @property
    def available(self) -> bool:
        """Whether the last poll read this entity's sub-system."""
        if not super().available:
            return False
        subsystem = self._subsystem
        return subsystem is None or subsystem in self.coordinator.data.updated

    @property
    def device_info(self) -> DeviceInfo:
        info = DeviceInfo(
            identifiers={(DOMAIN, self._unique_device_id)},
            name= DEFAULT_NAME,
            manufacturer="Brink",
            model="Heat Recovery Ventilation",
        )
        # Read once at setup; None when the unit refused the registers.
        if (identity := self.device.identity) is not None:
            if software_version := identity.software_version:
                info["sw_version"] = software_version
            if hardware_version := identity.hardware_version:
                info["hw_version"] = hardware_version
            if serial_number := identity.serial_number:
                info["serial_number"] = serial_number
        return info
