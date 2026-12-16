import logging
from collections.abc import Awaitable
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from modbus_connection import ModbusError
from modbus_connection.model import UpdateReport

from .const import DOMAIN
from .lib.brink import Brink

_LOGGER = logging.getLogger(__name__)

# The unit is local, but its values (temperatures, flows, counters) change slowly.
# Writes refresh at once or assume the new value, so controls stay responsive.
SCAN_INTERVAL = timedelta(seconds=15)


class BrinkHrvModbusCoordinator(DataUpdateCoordinator[UpdateReport]):
    """Poll every sub-system of the HRV; the data is the poll's UpdateReport."""

    _failed: frozenset[str] = frozenset()

    def __init__(
        self, hass: HomeAssistant, config_entry: ConfigEntry | None, device: Brink
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Brink HRV Modbus Coordinator",
            update_interval=SCAN_INTERVAL,
        )
        self.device = device
        self.last_fan_position = 1
        # The fan position Home Assistant holds the unit at: the last one it
        # wrote, or read back while the unit was in switch control mode.
        self._held_position: int | None = None

    async def _async_restore_switch_control(self, report: UpdateReport) -> None:
        """Write the held fan position again once the unit has dropped it.

        The unit clears its Modbus control registers (8000-8011) when it loses
        power, and then follows its wall switch. The integration only ever
        sets switch control mode (8000 = 1), so reading 0 there while holding
        a position means the unit has forgotten it.
        """
        if "control" not in report.updated:
            return
        control = self.device.control
        if control.mode == 1:
            self._held_position = control.switch_position
            return
        if control.mode != 0 or self._held_position is None:
            return

        position = self._held_position
        _LOGGER.info(
            "The HRV left Modbus switch control, e.g. after a power loss; "
            "setting the fan position back to %s",
            position,
        )
        try:
            await self.device.async_set_switch_position(position)
        except ModbusError as err:
            _LOGGER.warning("Failed to set the fan position back: %s", err)
            return
        control.assume("mode", 1)
        control.assume("switch_position", position)

    async def _async_update_data(self) -> UpdateReport:
        try:
            report = await self.device.async_update()
        except ModbusError as err:
            raise UpdateFailed(f"Modbus read failed: {err}") from err

        if not report.updated:
            # No sub-system answered: the unit is unreachable as a whole.
            errors = list(report.failed.values())
            raise UpdateFailed(f"Modbus read failed: {errors[0]}") from ExceptionGroup(
                "every sub-system failed", errors
            )

        # Log a sub-system once when its entities become unavailable and once
        # when they are back, not on every poll. A unit that is unreachable as a
        # whole is logged by the DataUpdateCoordinator itself.
        for name in sorted(report.failed.keys() - self._failed):
            _LOGGER.info(
                "Failed to fetch %s, its entities are unavailable: %s",
                name,
                report.failed[name],
            )
        for name in sorted(self._failed - report.failed.keys()):
            _LOGGER.info("Fetching %s recovered, its entities are available", name)
        self._failed = frozenset(report.failed)
        await self._async_restore_switch_control(report)
        return report

    async def _async_write(self, write: Awaitable[None]) -> None:
        """Await a register write, raising a HomeAssistantError when it fails.

        Entity actions call the setters below, so a failed write surfaces in the
        UI instead of being logged and ignored.
        """
        try:
            await write
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    async def set_switch_position(self, position: int) -> None:
        await self._async_write(self.device.async_set_switch_position(position))

        self._held_position = position
        if position > 0:
            self.last_fan_position = position

    async def set_standby_mode(self, value: int) -> None:
        """Write the standby command register 8003 (write 1=standby, 2=normal)."""
        control = self.device.control
        await self._async_write(control.write("standby", value))

        # 8003 reads back 1 in standby and 0 otherwise.
        control.assume("standby", 1 if value == 1 else 0)
        self.async_update_listeners()

    async def set_signal_output(self, value: int) -> None:
        """Write the signal output setting register (6170)."""
        settings = self.device.settings
        await self._async_write(settings.write("signal_output", value))

        # Optimistically reflect the new value and notify entities. We deliberately do
        # NOT force an immediate refresh: the unit applies this setting with a short
        # internal delay, so re-reading 6170 now returns the old value and snaps the
        # select back. The regular poll confirms it once the unit has committed.
        settings.assume("signal_output", value)
        self.async_update_listeners()

    async def reset_filter_warning(self) -> None:
        await self._async_write(self.device.async_reset_filter_warning())

    async def reset_appliance(self) -> None:
        """Reset the unit (register 8011)."""
        await self._async_write(self.device.async_reset_appliance())

    async def set_filter_warning_days(self, days: int) -> None:
        await self._async_write(self.device.settings.write("filter_warning_days", days))
        await self.async_request_refresh()

    async def set_bypass_mode(self, value: int) -> None:
        """Write the bypass mode override register (6100)."""
        bypass = self.device.bypass_settings
        await self._async_write(bypass.write("mode", value))

        # Optimistically reflect the new value, same as set_signal_output: the
        # regular poll confirms it once the unit has committed the change.
        bypass.assume("mode", value)
        self.async_update_listeners()

    async def set_bypass_temperature_from_dwelling(self, value: float) -> None:
        """Write the bypass-open dwelling temperature threshold (register 6101)."""
        await self._async_write(
            self.device.bypass_settings.write("temperature_from_dwelling", value)
        )
        await self.async_request_refresh()

    async def set_bypass_temperature_from_outside(self, value: float) -> None:
        """Write the bypass-open outside temperature threshold (register 6102)."""
        await self._async_write(
            self.device.bypass_settings.write("temperature_from_outside", value)
        )
        await self.async_request_refresh()

    async def set_bypass_temperature_hysteresis(self, value: float) -> None:
        """Write the bypass temperature hysteresis (register 6103)."""
        await self._async_write(
            self.device.bypass_settings.write("temperature_hysteresis", value)
        )
        await self.async_request_refresh()

    async def set_bypass_boost(self, value: int) -> None:
        """Write the bypass boost register (6104)."""
        bypass = self.device.bypass_settings
        await self._async_write(bypass.write("boost", value))

        bypass.assume("boost", value)
        self.async_update_listeners()
