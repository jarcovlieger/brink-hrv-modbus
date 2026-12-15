"""Base for sensors with a TOTAL or TOTAL_INCREASING state class."""

from __future__ import annotations

from homeassistant.components.sensor import RestoreSensor, SensorStateClass
from homeassistant.core import callback

from ..entity import BrinkEntity


class BrinkTotalSensor(BrinkEntity, RestoreSensor):
    """A counter that keeps its last value while the HRV does not answer.

    A gap in a total damages long-term statistics, so the sensor stays
    available, restores its value across restarts and keeps the last value
    it read when a poll fails. Subclasses implement ``_read_value``.
    """

    @property
    def available(self) -> bool:
        """Always available, so statistics see no gap."""
        return True

    def _read_value(self) -> int | float | None:
        """Return the value of the last poll, ``None`` if it was not read."""
        raise NotImplementedError

    async def async_added_to_hass(self) -> None:
        """Restore the last value before the first poll result is applied."""
        await super().async_added_to_hass()
        if (last_data := await self.async_get_last_sensor_data()) is not None:
            self._attr_native_value = last_data.native_value
        self._process_data()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._process_data()
        super()._handle_coordinator_update()

    def _process_data(self) -> None:
        subsystem = self._subsystem
        if subsystem is not None and subsystem not in self.coordinator.data.updated:
            return  # this poll did not read the counter; keep the last value
        value = self._read_value()
        if value is None:
            return
        last = self._attr_native_value
        if (
            self._attr_state_class is SensorStateClass.TOTAL_INCREASING
            and isinstance(last, (int, float))
            and last * 0.99 <= value < last
        ):
            # A small dip is a read glitch, not a reset: keep the higher value.
            return
        self._attr_native_value = value
