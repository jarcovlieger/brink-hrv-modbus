"""Tests for the sensor platform."""

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.sensor import ATTR_STATE_CLASS, SensorStateClass
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant, State
from modbus_connection import IllegalDataAddressError, ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    mock_restore_cache_with_extra_data,
)

from custom_components.brink_ventilation.coordinator import SCAN_INTERVAL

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


async def test_counters_report_device_values(
    hass: HomeAssistant, brink_unit: MockModbusUnit
) -> None:
    brink_unit.input[4113] = [1, 2, 300, 0, 450]

    await async_setup_integration(hass)

    assert hass.states.get("sensor.brink_hrv_modbus_operating_hours").state == str(
        (1 << 16) | 2
    )
    assert hass.states.get("sensor.brink_hrv_modbus_filter_used_in_hours").state == "300"
    assert hass.states.get("sensor.brink_hrv_modbus_filter_used_in_m3_h").state == "450"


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
