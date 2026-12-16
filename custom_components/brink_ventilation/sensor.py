"""Platform for sensor integration."""

from __future__ import annotations

import logging

from .sensors.supply_fan_status_sensor import SupplyFanStatusSensor
from .sensors.supply_temperature_sensor import SupplyTemperatureSensor
from .sensors.supply_humidity_sensor import SupplyHumiditySensor
from .sensors.exhaust_fan_status_sensor import ExhaustFanStatusSensor
from .sensors.exhaust_temperature_sensor import ExhaustTemperatureSensor 
from .sensors.exhaust_humidity_sensor import ExhaustHumiditySensor
from .sensors.bypass_status_sensor import BypassStatusSensor
from .sensors.preheater_status_sensor import PreheaterStatusSensor
from .sensors.preheater_capacity_sensor import PreheaterCapacitySensor
from .sensors.frost_status_sensor import FrostStatusSensor
from .sensors.frost_heater_power_sensor import FrostHeaterPowerSensor
from .sensors.frost_fan_reduction_sensor import FrostFanReductionSensor
from .sensors.operating_hours_sensor import OperatingHoursSensor
from .sensors.filter_used_in_hours_sensor import FilterUsedInHoursSensor
from .sensors.filter_used_in_cubic_meters_per_hour_sensor import FilterUsedInCubicMetersPerHourSensor
from .sensors.co2_sensor_1_status_sensor import CO2Sensor1StatusSensor
from .sensors.co2_sensor_2_status_sensor import CO2Sensor2StatusSensor
from .sensors.co2_sensor_3_status_sensor import CO2Sensor3StatusSensor
from .sensors.co2_sensor_4_status_sensor import CO2Sensor4StatusSensor
from .sensors.co2_sensor_1_sensor import CO2Sensor1Sensor
from .sensors.co2_sensor_2_sensor import CO2Sensor2Sensor
from .sensors.co2_sensor_3_sensor import CO2Sensor3Sensor
from .sensors.co2_sensor_4_sensor import CO2Sensor4Sensor
from .sensors.supply_flow_setpoint_sensor import SupplyFlowSetpointSensor
from .sensors.supply_flow_sensor import SupplyFlowSensor
from .sensors.exhaust_flow_setpoint_sensor import ExhaustFlowSetpointSensor
from .sensors.exhaust_flow_sensor import ExhaustFlowSensor
from .sensors.active_function_sensor import ActiveFunctionSensor
from .sensors.supply_pressure_sensor import SupplyPressureSensor
from .sensors.exhaust_pressure_sensor import ExhaustPressureSensor
from .sensors.supply_fan_speed_sensor import SupplyFanSpeedSensor
from .sensors.exhaust_fan_speed_sensor import ExhaustFanSpeedSensor
from .sensors.supply_mass_flow_sensor import SupplyMassFlowSensor
from .sensors.exhaust_mass_flow_sensor import ExhaustMassFlowSensor
from .sensors.supply_anemometer_speed_sensor import SupplyAnemometerSpeedSensor
from .sensors.exhaust_anemometer_speed_sensor import ExhaustAnemometerSpeedSensor
from .sensors.ventilation_mode_sensor import VentilationModeSensor
from .sensors.fan_control_type_sensor import FanControlTypeSensor
from .sensors.total_flow_sensor import TotalFlowSensor
from .sensors.bypass_position_sensor import BypassPositionSensor
from .sensors.flow_switch_position_sensor import FlowSwitchPositionSensor
from .sensors.ntc1_temperature_sensor import Ntc1TemperatureSensor
from .sensors.ntc2_temperature_sensor import Ntc2TemperatureSensor
from .sensors.rht_humidity_sensor import RhtHumiditySensor

# Entities read from the coordinator; it polls the unit, so no limit is needed.
PARALLEL_UPDATES = 0

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        SupplyFanStatusSensor(coordinator, entry.entry_id),
        SupplyTemperatureSensor(coordinator, entry.entry_id),
        SupplyHumiditySensor(coordinator, entry.entry_id),
        ExhaustTemperatureSensor(coordinator, entry.entry_id),
        ExhaustHumiditySensor(coordinator, entry.entry_id),
        ExhaustFanStatusSensor(coordinator, entry.entry_id),
        BypassStatusSensor(coordinator, entry.entry_id),
        PreheaterStatusSensor(coordinator, entry.entry_id),
        PreheaterCapacitySensor(coordinator, entry.entry_id),
        FrostStatusSensor(coordinator, entry.entry_id),
        FrostHeaterPowerSensor(coordinator, entry.entry_id),
        FrostFanReductionSensor(coordinator, entry.entry_id),
        OperatingHoursSensor(coordinator, entry.entry_id),
        FilterUsedInHoursSensor(coordinator, entry.entry_id),
        FilterUsedInCubicMetersPerHourSensor(coordinator, entry.entry_id),
        CO2Sensor1StatusSensor(coordinator, entry.entry_id),
        CO2Sensor2StatusSensor(coordinator, entry.entry_id),
        CO2Sensor3StatusSensor(coordinator, entry.entry_id),
        CO2Sensor4StatusSensor(coordinator, entry.entry_id),
        CO2Sensor1Sensor(coordinator, entry.entry_id),
        CO2Sensor2Sensor(coordinator, entry.entry_id),
        CO2Sensor3Sensor(coordinator, entry.entry_id),
        CO2Sensor4Sensor(coordinator, entry.entry_id),
        SupplyFlowSetpointSensor(coordinator, entry.entry_id),
        SupplyFlowSensor(coordinator, entry.entry_id),
        ExhaustFlowSetpointSensor(coordinator, entry.entry_id),
        ExhaustFlowSensor(coordinator, entry.entry_id),
        ActiveFunctionSensor(coordinator, entry.entry_id),
        SupplyPressureSensor(coordinator, entry.entry_id),
        ExhaustPressureSensor(coordinator, entry.entry_id),
        SupplyFanSpeedSensor(coordinator, entry.entry_id),
        ExhaustFanSpeedSensor(coordinator, entry.entry_id),
        SupplyMassFlowSensor(coordinator, entry.entry_id),
        ExhaustMassFlowSensor(coordinator, entry.entry_id),
        SupplyAnemometerSpeedSensor(coordinator, entry.entry_id),
        ExhaustAnemometerSpeedSensor(coordinator, entry.entry_id),
        VentilationModeSensor(coordinator, entry.entry_id),
        FanControlTypeSensor(coordinator, entry.entry_id),
        TotalFlowSensor(coordinator, entry.entry_id),
        BypassPositionSensor(coordinator, entry.entry_id),
        FlowSwitchPositionSensor(coordinator, entry.entry_id),
        Ntc1TemperatureSensor(coordinator, entry.entry_id),
        Ntc2TemperatureSensor(coordinator, entry.entry_id),
        RhtHumiditySensor(coordinator, entry.entry_id),
        ])

