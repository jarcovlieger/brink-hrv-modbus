"""Unit tests for the Brink HRV Modbus coordinator."""

import logging

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed
from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusUnit

from custom_components.brink_ventilation.coordinator import BrinkHrvModbusCoordinator
from custom_components.brink_ventilation.lib.brink import Brink


@pytest.fixture
def coordinator(hass: HomeAssistant, brink_unit: MockModbusUnit) -> BrinkHrvModbusCoordinator:
    return BrinkHrvModbusCoordinator(hass, None, Brink(brink_unit))


async def test_update_returns_report_and_fills_device(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4031] = [100, 95]
    brink_unit.holding[6100] = 2

    report = await coordinator._async_update_data()

    assert report.updated == set(Brink.ALL)
    assert coordinator.device.ventilation.supply_flow_setpoint == 100
    assert coordinator.device.ventilation.supply_flow == 95
    assert coordinator.device.bypass_settings.mode == 2


async def test_failing_sub_system_is_reported_and_logged_once(
    coordinator: BrinkHrvModbusCoordinator,
    brink_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    brink_unit.fail_read(4200, IllegalDataAddressError(), register_type="input")

    first = await coordinator._async_update_data()
    second = await coordinator._async_update_data()

    assert set(first.failed) == set(second.failed) == {"co2"}
    assert "co2" not in second.updated
    # Logged once, at info level (Silver rule log-when-unavailable).
    records = [r for r in caplog.records if "Failed to fetch co2" in r.message]
    assert len(records) == 1
    assert records[0].levelno == logging.INFO
    assert "unavailable" in records[0].message

    # Its recovery is logged once too.
    brink_unit.fail_read(4200, None, register_type="input")
    assert (await coordinator._async_update_data()).failed == {}
    await coordinator._async_update_data()
    recovered = [r for r in caplog.records if "Fetching co2 recovered" in r.message]
    assert len(recovered) == 1
    assert recovered[0].levelno == logging.INFO

    # It is logged again when it fails again after recovering.
    brink_unit.fail_read(4200, IllegalDataAddressError(), register_type="input")
    await coordinator._async_update_data()
    assert caplog.text.count("Failed to fetch co2") == 2


async def test_update_fails_when_no_sub_system_answers(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    brink_unit.fail_requests(IllegalDataAddressError())

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()


@pytest.mark.parametrize(
    "error", [ModbusConnectionError("link down"), ModbusTimeoutError("no answer")]
)
async def test_update_fails_on_dead_link(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit, error
) -> None:
    brink_unit.fail_requests(error)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()


async def _first_refresh(coordinator: BrinkHrvModbusCoordinator) -> None:
    await coordinator.async_refresh()
    assert coordinator.last_update_success


async def test_set_bypass_mode_writes_and_assumes_value(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)

    await coordinator.set_bypass_mode(1)

    assert brink_unit.holding[6100] == 1
    assert coordinator.device.bypass_settings.mode == 1


async def test_set_signal_output_does_not_read_back_at_once(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)
    brink_unit.read_events.clear()

    await coordinator.set_signal_output(2)

    assert brink_unit.holding[6170] == 2
    assert coordinator.device.settings.signal_output == 2
    assert brink_unit.read_events == []


async def test_set_standby_mode_assumes_readback_value(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)

    await coordinator.set_standby_mode(1)
    assert brink_unit.holding[8003] == 1
    assert coordinator.device.control.standby == 1

    await coordinator.set_standby_mode(2)
    assert brink_unit.holding[8003] == 2
    assert coordinator.device.control.standby == 0


@pytest.mark.parametrize(
    ("setter", "field", "address"),
    [
        ("set_bypass_temperature_from_dwelling", "temperature_from_dwelling", 6101),
        ("set_bypass_temperature_from_outside", "temperature_from_outside", 6102),
        ("set_bypass_temperature_hysteresis", "temperature_hysteresis", 6103),
    ],
)
async def test_set_bypass_temperature_writes_and_refreshes(
    coordinator: BrinkHrvModbusCoordinator,
    brink_unit: MockModbusUnit,
    setter: str,
    field: str,
    address: int,
) -> None:
    await _first_refresh(coordinator)

    await getattr(coordinator, setter)(23.5)
    await coordinator.async_shutdown()  # cancel the debouncer's pending cooldown timer

    assert brink_unit.holding[address] == 235
    assert getattr(coordinator.device.bypass_settings, field) == 23.5


async def test_set_filter_warning_days_writes_and_refreshes(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)

    await coordinator.set_filter_warning_days(120)
    await coordinator.async_shutdown()

    assert brink_unit.holding[6120] == 120
    assert coordinator.device.settings.filter_warning_days == 120


async def test_set_bypass_boost_writes_and_assumes_value(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)

    await coordinator.set_bypass_boost(1)

    assert brink_unit.holding[6104] == 1
    assert coordinator.device.bypass_settings.boost == 1


async def test_reset_filter_warning_writes_register(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await coordinator.reset_filter_warning()

    assert brink_unit.holding[8010] == 1


async def test_failed_write_raises_and_keeps_state(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)
    brink_unit.fail_write(6104, ModbusConnectionError("no response"))

    with pytest.raises(HomeAssistantError) as exc_info:
        await coordinator.set_bypass_boost(1)

    assert exc_info.value.translation_key == "write_failed"
    assert coordinator.device.bypass_settings.boost == 0


async def test_failed_mode_switch_does_not_write_position(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    brink_unit.fail_write(8000, ModbusConnectionError("no response"))

    with pytest.raises(HomeAssistantError):
        await coordinator.set_switch_position(3)

    assert 8001 not in brink_unit.holding
    assert coordinator.last_fan_position == 1


async def test_set_switch_position_remembers_last_position(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await coordinator.set_switch_position(3)
    await coordinator.set_switch_position(0)

    assert brink_unit.holding[8000] == 1
    assert brink_unit.holding[8001] == 0
    assert coordinator.last_fan_position == 3


def _record_writes(brink_unit: MockModbusUnit) -> list[tuple[int, list[int]]]:
    writes: list[tuple[int, list[int]]] = []
    brink_unit.on_write(lambda event: writes.append((event.address, event.values)))
    return writes


async def test_position_read_in_switch_mode_is_restored_after_power_loss(
    coordinator: BrinkHrvModbusCoordinator,
    brink_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    brink_unit.holding[8000] = [1, 2]
    await _first_refresh(coordinator)
    writes = _record_writes(brink_unit)

    brink_unit.holding[8000] = [0, 0]  # the unit lost power
    with caplog.at_level(logging.INFO):
        await _first_refresh(coordinator)

    assert writes == [(8000, [1]), (8001, [2])]
    assert coordinator.device.control.mode == 1
    assert coordinator.device.control.switch_position == 2
    assert "setting the fan position back to 2" in caplog.text


async def test_written_position_is_restored_after_power_loss(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await _first_refresh(coordinator)
    await coordinator.set_switch_position(3)
    writes = _record_writes(brink_unit)

    brink_unit.holding[8000] = [0, 0]
    await _first_refresh(coordinator)

    assert writes == [(8000, [1]), (8001, [3])]


async def test_holiday_position_is_restored_too(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    await coordinator.set_switch_position(0)
    writes = _record_writes(brink_unit)

    brink_unit.holding[8000] = [0, 2]
    await _first_refresh(coordinator)

    assert writes == [(8000, [1]), (8001, [0])]


async def test_nothing_is_restored_without_a_held_position(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    writes = _record_writes(brink_unit)

    await _first_refresh(coordinator)
    await _first_refresh(coordinator)

    assert writes == []


async def test_nothing_is_restored_while_control_fails_to_read(
    coordinator: BrinkHrvModbusCoordinator, brink_unit: MockModbusUnit
) -> None:
    brink_unit.holding[8000] = [1, 2]
    await _first_refresh(coordinator)
    writes = _record_writes(brink_unit)

    brink_unit.fail_read(8000, IllegalDataAddressError())
    await _first_refresh(coordinator)

    assert writes == []


async def test_failed_restore_is_logged_and_the_poll_succeeds(
    coordinator: BrinkHrvModbusCoordinator,
    brink_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    brink_unit.holding[8000] = [1, 2]
    await _first_refresh(coordinator)
    brink_unit.holding[8000] = [0, 0]
    brink_unit.fail_write(8000, ModbusConnectionError("no response"))

    await _first_refresh(coordinator)

    assert "Failed to set the fan position back" in caplog.text
    assert coordinator.device.control.mode == 0
