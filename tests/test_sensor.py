"""Tests for the sensor platform."""

from unittest.mock import MagicMock

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.sensor import ATTR_STATE_CLASS, SensorStateClass
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_ICON,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from modbus_connection import IllegalDataAddressError, ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    mock_restore_cache_with_extra_data,
)

from custom_components.brink_ventilation.coordinator import SCAN_INTERVAL
from custom_components.brink_ventilation.sensors.total_sensor import BrinkTotalSensor

from .common import async_setup_integration


async def _async_poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let the coordinator run its next poll."""
    freezer.tick(SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_flow_sensors_report_device_values(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4031] = [100, 95]
    brink_unit.input[4041] = [90, 85]

    await async_setup_integration(hass)

    expected = {
        "sensor.brink_hrv_modbus_supply_flow_setpoint": "100",
        "sensor.brink_hrv_modbus_supply_flow": "95",
        "sensor.brink_hrv_modbus_exhaust_flow_setpoint": "90",
        "sensor.brink_hrv_modbus_exhaust_flow": "85",
    }
    for entity_id, expected_state in expected.items():
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "m³/h"
        assert state.attributes[ATTR_DEVICE_CLASS] == "volume_flow_rate"
        assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT


async def test_active_function_sensor_maps_known_value_to_name(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4020] = 8

    await async_setup_integration(hass)

    state = hass.states.get("sensor.brink_hrv_modbus_active_function")
    assert state is not None
    assert state.state == "Bypass Boost"
    assert state.attributes[ATTR_DEVICE_CLASS] == "enum"


async def test_active_function_sensor_falls_back_to_unknown(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4020] = 99

    await async_setup_integration(hass)

    state = hass.states.get("sensor.brink_hrv_modbus_active_function")
    assert state is not None
    assert state.state == "Unknown"


async def test_pressure_sensors_report_pascal(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4023] = [1234, 987]

    await async_setup_integration(hass)

    for entity_id, expected_state in (
        ("sensor.brink_hrv_modbus_supply_pressure", "123.4"),
        ("sensor.brink_hrv_modbus_exhaust_pressure", "98.7"),
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "Pa"
        assert state.attributes[ATTR_DEVICE_CLASS] == "pressure"
        assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT


async def test_fan_speed_sensors_report_rpm(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4034] = 1450
    brink_unit.input[4044] = 1380

    await async_setup_integration(hass)

    for entity_id, expected_state in (
        ("sensor.brink_hrv_modbus_supply_fan_speed", "1450"),
        ("sensor.brink_hrv_modbus_exhaust_fan_speed", "1380"),
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "rpm"
        assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_mass_flow_and_anemometer_sensors_report_device_values(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4033] = [120, 1450, 800]
    brink_unit.input[4043] = [110, 1380, 750]

    await async_setup_integration(hass)

    for entity_id, expected_state, unit in (
        ("sensor.brink_hrv_modbus_supply_mass_flow", "120", "kg/h"),
        ("sensor.brink_hrv_modbus_exhaust_mass_flow", "110", "kg/h"),
        ("sensor.brink_hrv_modbus_supply_anemometer_speed", "800", "rpm"),
        ("sensor.brink_hrv_modbus_exhaust_anemometer_speed", "750", "rpm"),
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == unit


async def test_mass_flow_and_anemometer_sensors_are_disabled_by_default(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    entity_registry = er.async_get(hass)

    for name in (
        "supply_mass_flow",
        "exhaust_mass_flow",
        "supply_anemometer_speed",
        "exhaust_anemometer_speed",
    ):
        entry = entity_registry.async_get(f"sensor.brink_hrv_modbus_{name}")
        assert entry is not None, f"{name} is not registered"
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


@pytest.mark.parametrize(
    ("raw", "control_type", "mode"),
    [
        pytest.param([1, 2], "Constant Flow", "Normal", id="known"),
        pytest.param([99, 99], "Unknown", "Unknown", id="unknown"),
    ],
)
async def test_control_type_and_ventilation_mode_sensors(
    hass: HomeAssistant,
    brink_unit: MockModbusUnit,
    raw: list[int],
    control_type: str,
    mode: str,
) -> None:
    brink_unit.input[4021] = raw

    await async_setup_integration(hass)

    for entity_id, expected_state in (
        ("sensor.brink_hrv_modbus_fan_control_type", control_type),
        ("sensor.brink_hrv_modbus_ventilation_mode", mode),
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_DEVICE_CLASS] == "enum"


async def test_bypass_position_sensor_reports_steps(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4050] = [1, 120]

    await async_setup_integration(hass)

    state = hass.states.get("sensor.brink_hrv_modbus_bypass_position")
    assert state is not None
    assert state.state == "120"
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(3, "High", id="high"),
        pytest.param(255, "Invalid", id="invalid"),
        pytest.param(7, "Unknown", id="unknown"),
    ],
)
async def test_flow_switch_position_sensor(
    hass: HomeAssistant, brink_unit: MockModbusUnit, raw: int, expected: str
) -> None:
    brink_unit.input[4080] = raw

    await async_setup_integration(hass)

    state = hass.states.get("sensor.brink_hrv_modbus_flow_switch_position")
    assert state is not None
    assert state.state == expected
    assert state.attributes[ATTR_DEVICE_CLASS] == "enum"


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_ntc_and_rht_sensors_report_device_values(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4081] = [0x10000 - 35, 182, 48]

    await async_setup_integration(hass)

    for entity_id, expected_state, unit in (
        ("sensor.brink_hrv_modbus_ntc1_temperature", "-3.5", "°C"),
        ("sensor.brink_hrv_modbus_ntc2_temperature", "18.2", "°C"),
        ("sensor.brink_hrv_modbus_rht_humidity", "48", "%"),
    ):
        state = hass.states.get(entity_id)
        assert state is not None, f"{entity_id} was not set up"
        assert state.state == expected_state
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == unit


async def test_ntc_and_rht_sensors_are_disabled_by_default(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    entity_registry = er.async_get(hass)

    for name in ("ntc1_temperature", "ntc2_temperature", "rht_humidity"):
        entry = entity_registry.async_get(f"sensor.brink_hrv_modbus_{name}")
        assert entry is not None, f"{name} is not registered"
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_counters_report_device_values(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4113] = [1, 2, 300, 0, 450]
    brink_unit.input[4118] = [1, 0]

    await async_setup_integration(hass)

    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == str(
        (1 << 16) | 2
    )
    assert hass.states.get("sensor.brink_hrv_modbus_filter_used_in_hours").state == "300"
    assert hass.states.get("sensor.brink_hrv_modbus_filter_used_in_m3_h").state == "450"
    total = hass.states.get("sensor.brink_hrv_modbus_total_flow")
    assert total.state == str(1 << 16)
    assert total.attributes[ATTR_UNIT_OF_MEASUREMENT] == "m³/h"
    assert total.attributes[ATTR_STATE_CLASS] == SensorStateClass.TOTAL_INCREASING


async def test_sensor_unavailable_only_while_its_sub_system_fails(
    hass: HomeAssistant, brink_unit: MockModbusUnit, freezer: FrozenDateTimeFactory
) -> None:
    brink_unit.input[4036] = 215
    brink_unit.input[4060] = [2, 40]
    await async_setup_integration(hass)
    assert hass.states.get("sensor.brink_hrv_modbus_preheater_capacity").state == "40"

    brink_unit.fail_read(4060, IllegalDataAddressError(), register_type="input")
    await _async_poll(hass, freezer)

    assert hass.states.get("sensor.brink_hrv_modbus_preheater_capacity").state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.brink_hrv_modbus_frost_status").state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.brink_hrv_modbus_supply_temperature").state == "21.5"

    brink_unit.fail_read(4060, None, register_type="input")
    await _async_poll(hass, freezer)

    assert hass.states.get("sensor.brink_hrv_modbus_preheater_capacity").state == "40"


async def test_counters_stay_available_when_unit_does_not_answer(
    hass: HomeAssistant, brink_unit: MockModbusUnit, freezer: FrozenDateTimeFactory
) -> None:
    brink_unit.input[4113] = [0, 1234, 300]
    await async_setup_integration(hass)

    brink_unit.fail_requests(ModbusConnectionError("link down"))
    await _async_poll(hass, freezer)

    assert hass.states.get("sensor.brink_hrv_modbus_supply_temperature").state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == "1234"
    assert hass.states.get("sensor.brink_hrv_modbus_filter_used_in_hours").state == "300"


async def test_counter_keeps_restored_value_while_its_sub_system_fails(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State("sensor.brink_hrv_modbus_operating_hours", "1200"),
                {"native_value": 1200, "native_unit_of_measurement": "h"},
            )
        ],
    )
    brink_unit.fail_read(4113, IllegalDataAddressError(), register_type="input")

    await async_setup_integration(hass)

    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == "1200"


async def test_counter_ignores_small_dip(
    hass: HomeAssistant, brink_unit: MockModbusUnit, freezer: FrozenDateTimeFactory
) -> None:
    brink_unit.input[4113] = [0, 1000]
    await async_setup_integration(hass)

    brink_unit.input[4113] = [0, 995]
    await _async_poll(hass, freezer)
    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == "1000"

    brink_unit.input[4113] = [0, 10]  # a reset, not a glitch
    await _async_poll(hass, freezer)
    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == "10"


@pytest.mark.parametrize(
    ("status", "state", "icon"),
    [
        pytest.param(3, "Idle", "mdi:fan-off", id="idle"),
        pytest.param(4, "Running", "mdi:fan", id="running"),
        pytest.param(6, "Error", "mdi:fan-alert", id="error"),
        pytest.param(0, "Unknown", "mdi:fan-alert", id="unknown"),
    ],
)
async def test_fan_status_sensors_map_status_to_name_and_icon(
    hass: HomeAssistant, brink_unit: MockModbusUnit, status: int, state: str, icon: str
) -> None:
    brink_unit.input[4030] = status
    brink_unit.input[4040] = status

    await async_setup_integration(hass)

    for entity_id in (
        "sensor.brink_hrv_modbus_supply_fan_status",
        "sensor.brink_hrv_modbus_exhaust_fan_status",
    ):
        sensor = hass.states.get(entity_id)
        assert sensor is not None, f"{entity_id} was not set up"
        assert sensor.state == state
        assert sensor.attributes[ATTR_ICON] == icon


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_co2_sensors_report_concentration_and_status(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    # Status and concentration of sensor 1 to 4.
    brink_unit.input[4200] = [4, 450, 2, 600, 0, 700, 6, 800]

    await async_setup_integration(hass)

    for number, status, ppm in (
        (1, "Running", "450"),
        (2, "Idle", "600"),
        (3, "Error", "700"),
        (4, "Self Test", "800"),
    ):
        sensor = hass.states.get(f"sensor.brink_hrv_modbus_co2_sensor_{number}")
        assert sensor is not None, f"CO2 sensor {number} was not set up"
        assert sensor.state == ppm
        assert sensor.attributes[ATTR_UNIT_OF_MEASUREMENT] == "ppm"
        assert sensor.attributes[ATTR_DEVICE_CLASS] == "carbon_dioxide"
        status_sensor = hass.states.get(
            f"sensor.brink_hrv_modbus_co2_sensor_{number}_status"
        )
        assert status_sensor is not None, f"CO2 sensor {number} status was not set up"
        assert status_sensor.state == status


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_co2_status_sensors_fall_back_to_unknown(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4200] = [99, 0, 99, 0, 99, 0, 99, 0]

    await async_setup_integration(hass)

    for number in range(1, 5):
        state = hass.states.get(f"sensor.brink_hrv_modbus_co2_sensor_{number}_status")
        assert state.state == "Unknown"


async def test_co2_sensors_are_disabled_by_default(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    await async_setup_integration(hass)
    entity_registry = er.async_get(hass)

    for number in range(1, 5):
        for suffix in ("", "_status"):
            entity_id = f"sensor.brink_hrv_modbus_co2_sensor_{number}{suffix}"
            entry = entity_registry.async_get(entity_id)
            assert entry is not None, f"{entity_id} is not registered"
            assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
            assert hass.states.get(entity_id) is None


def test_total_sensor_needs_read_value() -> None:
    sensor = BrinkTotalSensor(MagicMock(), "entry")

    with pytest.raises(NotImplementedError):
        sensor._read_value()


def test_total_sensor_keeps_value_when_nothing_was_read() -> None:
    class Counter(BrinkTotalSensor):
        def _read_value(self) -> None:
            return None

    sensor = Counter(MagicMock(), "entry")
    sensor._attr_native_value = 1200

    sensor._process_data()

    assert sensor.native_value == 1200
