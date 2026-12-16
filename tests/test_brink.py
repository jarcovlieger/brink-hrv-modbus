"""Unit tests for the Brink device model, run against the in-memory Modbus unit."""

import pytest
from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
)
from modbus_connection.mock import MockModbusUnit, ReadEvent

from custom_components.brink_ventilation.lib.brink import Brink


async def test_update_reads_every_sub_system(brink_unit: MockModbusUnit) -> None:
    report = await Brink(brink_unit).async_update()

    assert report.updated == set(Brink.ALL)
    assert report.failed == {}


async def test_update_reads_contiguous_registers_in_one_request(
    brink_unit: MockModbusUnit,
) -> None:
    await Brink(brink_unit).async_update()

    assert sorted(brink_unit.read_events, key=lambda e: (e.register_type, e.address)) == [
        ReadEvent("holding", 6100, 5),
        ReadEvent("holding", 6120, 1),
        ReadEvent("holding", 6170, 1),
        ReadEvent("holding", 8000, 2),
        ReadEvent("holding", 8003, 1),
        ReadEvent("input", 4000, 6),
        ReadEvent("input", 4010, 3),
        ReadEvent("input", 4020, 1),
        ReadEvent("input", 4021, 4),
        ReadEvent("input", 4030, 3),
        ReadEvent("input", 4033, 3),
        ReadEvent("input", 4036, 2),
        ReadEvent("input", 4040, 3),
        ReadEvent("input", 4043, 3),
        ReadEvent("input", 4046, 2),
        ReadEvent("input", 4050, 2),
        ReadEvent("input", 4060, 2),
        ReadEvent("input", 4070, 3),
        ReadEvent("input", 4080, 4),
        ReadEvent("input", 4090, 1),
        ReadEvent("input", 4100, 1),
        ReadEvent("input", 4113, 5),
        ReadEvent("input", 4118, 2),
        ReadEvent("input", 4200, 8),
    ]


async def test_ventilation_values(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4020] = 8
    brink_unit.input[4030] = [4, 100, 95]
    brink_unit.input[4036] = [215, 55]
    brink_unit.input[4040] = [3, 90, 85]
    brink_unit.input[4046] = [198, 60]
    device = Brink(brink_unit)

    await device.async_update()

    ventilation = device.ventilation
    assert ventilation.active_function == 8
    assert ventilation.supply_fan_status == 4
    assert ventilation.supply_flow_setpoint == 100
    assert ventilation.supply_flow == 95
    assert ventilation.supply_temperature == 21.5
    assert ventilation.supply_humidity == 55
    assert ventilation.exhaust_fan_status == 3
    assert ventilation.exhaust_flow_setpoint == 90
    assert ventilation.exhaust_flow == 85
    assert ventilation.exhaust_temperature == 19.8
    assert ventilation.exhaust_humidity == 60


async def test_fan_pressures(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4023] = [1234, 987]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.fans.supply_pressure == 123.4
    assert device.fans.exhaust_pressure == 98.7


async def test_fan_control_type_and_ventilation_mode(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4021] = [1, 4]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.fans.control_type == 1
    assert device.fans.ventilation_mode == 4


async def test_fan_speeds(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4034] = 1450
    brink_unit.input[4044] = 1380
    device = Brink(brink_unit)

    await device.async_update()

    assert device.fans.supply_fan_speed == 1450
    assert device.fans.exhaust_fan_speed == 1380


async def test_fan_mass_flows_and_anemometers(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4033] = [120, 1450, 800]
    brink_unit.input[4043] = [110, 1380, 750]
    device = Brink(brink_unit)

    await device.async_update()

    fans = device.fans
    assert fans.supply_mass_flow == 120
    assert fans.supply_anemometer_speed == 800
    assert fans.exhaust_mass_flow == 110
    assert fans.exhaust_anemometer_speed == 750


async def test_temperature_below_zero(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4036] = 0x10000 - 25  # -2.5 degrees as a signed word
    device = Brink(brink_unit)

    await device.async_update()

    assert device.ventilation.supply_temperature == -2.5


async def test_status_values(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4050] = [4, 120]
    brink_unit.input[4060] = [2, 40]
    brink_unit.input[4070] = [7, 30, 20]
    brink_unit.input[4200] = [4, 650, 3, 700, 2, 750, 0, 800]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.bypass.status == 4
    assert device.bypass.position == 120
    assert device.frost.preheater_status == 2
    assert device.frost.preheater_capacity == 40
    assert device.frost.frost_status == 7
    assert device.frost.heater_power == 30
    assert device.frost.fan_reduction == 20
    co2 = device.co2
    assert [co2.sensor_1_status, co2.sensor_2_status, co2.sensor_3_status, co2.sensor_4_status] == [4, 3, 2, 0]
    assert [co2.sensor_1, co2.sensor_2, co2.sensor_3, co2.sensor_4] == [650, 700, 750, 800]


async def test_switch_position(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4080] = 255
    device = Brink(brink_unit)

    await device.async_update()

    assert device.peripherals.switch_position == 255


async def test_ntc_and_rht_values(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4081] = [0x10000 - 35, 182, 48]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.peripherals.ntc1_temperature == -3.5
    assert device.peripherals.ntc2_temperature == 18.2
    assert device.peripherals.rht_humidity == 48


async def test_signal_output_state(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4090] = 1
    device = Brink(brink_unit)

    await device.async_update()

    assert device.peripherals.signal_output == 1


async def test_filter_counters_combine_two_registers(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4100] = 1
    brink_unit.input[4113] = [1, 2, 300, 3, 4]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.filter.dirty is True
    assert device.filter.operating_hours == (1 << 16) | 2
    assert device.filter.used_hours == 300
    assert device.filter.used_volume == (3 << 16) | 4


async def test_total_flow_combines_two_registers(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4118] = [5, 6]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.totals.flow == (5 << 16) | 6


@pytest.mark.parametrize(("status", "dirty"), [(0, False), (1, True), (2, False)])
async def test_filter_dirty_only_on_status_one(
    brink_unit: MockModbusUnit, status: int, dirty: bool
) -> None:
    brink_unit.input[4100] = status
    device = Brink(brink_unit)
    assert device.filter.dirty is None

    await device.async_update()

    assert device.filter.dirty is dirty


async def test_settings_values(brink_unit: MockModbusUnit) -> None:
    brink_unit.holding[6100] = [2, 220, 100, 20, 1]
    brink_unit.holding[6120] = 90
    brink_unit.holding[6170] = 3
    brink_unit.holding[8000] = [1, 2]
    brink_unit.holding[8003] = 1
    device = Brink(brink_unit)

    await device.async_update()

    bypass = device.bypass_settings
    assert bypass.mode == 2
    assert bypass.temperature_from_dwelling == 22.0
    assert bypass.temperature_from_outside == 10.0
    assert bypass.temperature_hysteresis == 2.0
    assert bypass.boost == 1
    assert device.settings.filter_warning_days == 90
    assert device.settings.signal_output == 3
    assert device.control.mode == 1
    assert device.control.switch_position == 2
    assert device.control.standby == 1


@pytest.mark.parametrize(
    ("field", "address"),
    [
        ("temperature_from_dwelling", 6101),
        ("temperature_from_outside", 6102),
        ("temperature_hysteresis", 6103),
    ],
)
async def test_bypass_temperature_write_is_scaled(
    brink_unit: MockModbusUnit, field: str, address: int
) -> None:
    await Brink(brink_unit).bypass_settings.write(field, 22.5)

    assert brink_unit.holding[address] == 225


@pytest.mark.parametrize(
    ("component", "field", "address"),
    [
        ("bypass_settings", "mode", 6100),
        ("bypass_settings", "boost", 6104),
        ("settings", "filter_warning_days", 6120),
        ("settings", "signal_output", 6170),
        ("control", "standby", 8003),
    ],
)
async def test_setting_write(
    brink_unit: MockModbusUnit, component: str, field: str, address: int
) -> None:
    await getattr(Brink(brink_unit), component).write(field, 2)

    assert brink_unit.holding[address] == 2


async def test_readings_are_read_only(brink_unit: MockModbusUnit) -> None:
    with pytest.raises(AttributeError):
        await Brink(brink_unit).ventilation.write("supply_flow", 100)


async def test_switch_position_sets_switch_mode_first(brink_unit: MockModbusUnit) -> None:
    writes = []
    brink_unit.on_write(lambda event: writes.append((event.address, event.values)))

    await Brink(brink_unit).async_set_switch_position(3)

    assert writes == [(8000, [1]), (8001, [3])]


async def test_switch_position_skips_mode_already_set(brink_unit: MockModbusUnit) -> None:
    brink_unit.holding[8000] = 1
    device = Brink(brink_unit)
    await device.async_update()
    writes = []
    brink_unit.on_write(lambda event: writes.append((event.address, event.values)))

    await device.async_set_switch_position(2)

    assert writes == [(8001, [2])]


async def test_reset_filter_warning_writes_register(brink_unit: MockModbusUnit) -> None:
    await Brink(brink_unit).async_reset_filter_warning()

    assert brink_unit.holding[8010] == 1


async def test_reset_appliance_writes_register(brink_unit: MockModbusUnit) -> None:
    await Brink(brink_unit).async_reset_appliance()

    assert brink_unit.holding[8011] == 1


async def test_assume_shows_value_until_next_poll(brink_unit: MockModbusUnit) -> None:
    device = Brink(brink_unit)
    await device.async_update()

    device.settings.assume("signal_output", 2)
    assert device.settings.signal_output == 2

    await device.async_update()
    assert device.settings.signal_output == 0


async def test_assume_rejects_unknown_field(brink_unit: MockModbusUnit) -> None:
    with pytest.raises(AttributeError):
        Brink(brink_unit).settings.assume("nope", 1)


async def test_refused_sub_system_does_not_stop_the_others(
    brink_unit: MockModbusUnit,
) -> None:
    brink_unit.input[4036] = 215
    brink_unit.fail_read(4201, IllegalDataAddressError(), register_type="input")
    device = Brink(brink_unit)

    report = await device.async_update()

    assert report.updated == set(Brink.ALL) - {"co2"}
    assert isinstance(report.failed["co2"], IllegalDataAddressError)
    assert device.ventilation.supply_temperature == 21.5
    assert device.co2.sensor_1 is None


async def test_dropped_link_raises(brink_unit: MockModbusUnit) -> None:
    brink_unit.fail_requests(ModbusConnectionError("no answer"))

    with pytest.raises(ModbusConnectionError):
        await Brink(brink_unit).async_update()


async def test_read_raw_returns_register_values(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4036] = 215
    brink_unit.holding[6120] = 90

    raw = await Brink(brink_unit).async_read_raw()

    assert raw["input"][4036] == 215
    assert raw["holding"][6120] == 90
    assert 8010 not in raw["holding"]


async def test_identity_is_decoded(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4000] = [0x5301, 0x0103, 1, 0x0101, 42, 5]
    brink_unit.input[4010] = [0x1234, 0x5678, 0x9012]
    device = Brink(brink_unit)

    await device.async_update()

    identity = device.identity
    assert identity.software_version == "S1.01.03.0001"
    assert identity.hardware_version == "1.1"
    assert identity.serial_number == "123456789012"
    assert identity.appliance_type == 42
    assert identity.dipswitch == 5


async def test_identity_is_read_once(brink_unit: MockModbusUnit) -> None:
    device = Brink(brink_unit)

    await device.async_update()
    await device.async_update()

    assert [e.address for e in brink_unit.read_events].count(4000) == 1


async def test_identity_unknown_when_registers_are_blank(
    brink_unit: MockModbusUnit,
) -> None:
    device = Brink(brink_unit)

    await device.async_update()

    identity = device.identity
    assert identity.software_version is None
    assert identity.hardware_version is None
    assert identity.serial_number is None


async def test_serial_number_unknown_when_not_bcd(brink_unit: MockModbusUnit) -> None:
    brink_unit.input[4010] = [0x12AB, 0x5678, 0x9012]
    device = Brink(brink_unit)

    await device.async_update()

    assert device.identity.serial_number is None


async def test_refused_identity_does_not_stop_the_poll(
    brink_unit: MockModbusUnit,
) -> None:
    brink_unit.input[4036] = 215
    brink_unit.fail_read(4000, IllegalDataAddressError(), register_type="input")
    device = Brink(brink_unit)

    report = await device.async_update()

    assert device.identity is None
    assert report.updated == set(Brink.ALL)
    assert device.ventilation.supply_temperature == 21.5
