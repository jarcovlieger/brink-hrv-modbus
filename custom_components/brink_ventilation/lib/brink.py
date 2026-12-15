from modbus_connection import ModbusUnit


class Brink:
    """Registers of a Brink HRV, read and written through one Modbus unit.

    Failed requests raise `modbus_connection.ModbusError`.
    """

    def __init__(self, unit: ModbusUnit) -> None:
        self._unit = unit

    async def get_supply_fan_status(self) -> 'int':
        """
        Gets the supply fan status.
        :return: Fan status.
        """
        result = await self._unit.read_input_registers(4030, 1)
        return result[0] 
    
    async def get_supply_fan_temperature(self) -> 'float':
        """
        Gets the supply fan temperature.
        :return: Temperature in degrees Celsius.
        """
        result = await self._unit.read_input_registers(4036, 1)
        return result[0]/10.0 
    
    async def get_supply_fan_relative_humidity(self) -> 'int':
        """
        Gets the supply fan relative humidity.
        :return: Relative humidity in percentage.
        """
        result = await self._unit.read_input_registers(4037, 1)
        return result[0] 
    
    async def get_supply_fan_flow_setpoint(self) -> 'int':
        """
        Gets the desired supply air flow rate (register 4031).
        :return: Setpoint flow rate in m3/h.
        """
        result = await self._unit.read_input_registers(4031, 1)
        return result[0]

    async def get_supply_fan_flow(self) -> 'int':
        """
        Gets the current measured/calculated supply air flow rate (register 4032).
        :return: Actual flow rate in m3/h.
        """
        result = await self._unit.read_input_registers(4032, 1)
        return result[0]

    async def get_exhaust_fan_flow_setpoint(self) -> 'int':
        """
        Gets the desired exhaust air flow rate (register 4041).
        :return: Setpoint flow rate in m3/h.
        """
        result = await self._unit.read_input_registers(4041, 1)
        return result[0]

    async def get_exhaust_fan_flow(self) -> 'int':
        """
        Gets the current measured/calculated exhaust air flow rate (register 4042).
        :return: Actual flow rate in m3/h.
        """
        result = await self._unit.read_input_registers(4042, 1)
        return result[0]

    async def get_active_function(self) -> 'int':
        """
        Gets the HRA's overall active function (register 4020).
        :return: Active function code (0-14); see the Modbus documentation.
        """
        result = await self._unit.read_input_registers(4020, 1)
        return result[0]

    async def get_bypass_status(self) -> 'int':
        """
        Gets the bypass status (register 4050).
        :return: 0 = Initialize, 1 = Open, 2 = Close, 3 = Open, 4 = Closed.
        """
        result = await self._unit.read_input_registers(4050, 1)
        return result[0]

    async def get_preheater_status(self) -> 'int':
        """
        Gets the preheater status (register 4060).
        :return: 0 = Initialize, 1 = Inactive, 2 = Active, 3 = Test mode.
        """
        result = await self._unit.read_input_registers(4060, 1)
        return result[0]

    async def get_preheater_capacity(self) -> 'int':
        """
        Gets the preheater capacity (register 4061).
        :return: Capacity as a percentage (0-100) of the maximum capacity.
        """
        result = await self._unit.read_input_registers(4061, 1)
        return result[0]

    async def get_frost_status(self) -> 'int':
        """
        Gets the frost status (register 4070).
        :return: Frost state-machine code (0-16); see the Modbus documentation.
        """
        result = await self._unit.read_input_registers(4070, 1)
        return result[0]

    async def get_frost_heater_power(self) -> 'int':
        """
        Gets the frost heater power (register 4071).
        :return: Heater output as a percentage (0-100).
        """
        result = await self._unit.read_input_registers(4071, 1)
        return result[0]

    async def get_frost_fan_reduction(self) -> 'int':
        """
        Gets the fan frost reduction (register 4072).
        :return: Fan reduction as a percentage (0-100); 0 = no reduction, 100 = maximum.
        """
        result = await self._unit.read_input_registers(4072, 1)
        return result[0]

    async def get_exhaust_fan_status(self) -> 'int':
        """
        Gets the exhaust fan status.
        :return: Fan status.
        """
        result = await self._unit.read_input_registers(4040, 1)
        return result[0] 
    
    async def get_exhaust_fan_temperature(self) -> 'float':
        """
        Gets the exhaust fan temperature.
        :return: Temperature in degrees Celsius.
        """
        result = await self._unit.read_input_registers(4046, 1)
        return result[0]/10.0 
    
    async def get_exhaust_fan_relative_humidity(self) -> 'int':
        """
        Gets the exhaust fan relative humidity.
        :return: Relative humidity in percentage.
        """
        result = await self._unit.read_input_registers(4047, 1)
        return result[0] 
    
    async def get_operating_hours(self) -> 'int':
        """
        Gets the operating time in hours.
        :return: Operating time in hours.
        """
        result = await self._unit.read_input_registers(4113, 2)
        high_word = result[0]
        low_word = result[1]

        running_hours = (high_word << 16) | low_word

        return running_hours    

    async def get_filter_used_in_hours(self) -> 'int':
        """
        Gets the filter used in hours.
        :return: Filter used in hours.
        """
        result = await self._unit.read_input_registers(4115, 1)
        return result[0]
    
    async def get_filter_used_in_cubic_meters_per_hour(self) -> 'int':
        """
        Gets the filter used in cubic meters per hour.
        :return: Filter used in cubic meters per hour.
        """
        result = await self._unit.read_input_registers(4116, 2)
        high_word = result[0]
        low_word = result[1]

        cubic_meters_per_hour = (high_word << 16) | low_word

        return cubic_meters_per_hour    
    
    async def get_CO2_sensor_1_status(self) -> 'int':
        """
        Gets the CO2 sensor 1 status.
        :return: CO2 sensor 1 status.
        """
        result = await self._unit.read_input_registers(4200, 1)
        return result[0]
    
    async def get_CO2_sensor_1(self) -> 'int':
        """
        Gets the CO2 sensor 1.
        :return: CO2 sensor 1.
        """
        result = await self._unit.read_input_registers(4201, 1)
        return result[0]
    
    async def get_CO2_sensor_2_status(self) -> 'int':
        """
        Gets the CO2 sensor 2 status.
        :return: CO2 sensor 2 status.
        """
        result = await self._unit.read_input_registers(4202, 1)
        return result[0]
    
    async def get_CO2_sensor_2(self) -> 'int':
        """
        Gets the CO2 sensor 2.
        :return: CO2 sensor 2.
        """
        result = await self._unit.read_input_registers(4203, 1)
        return result[0]
    
    async def get_CO2_sensor_3_status(self) -> 'int':
        """
        Gets the CO2 sensor 3 status.
        :return: CO2 sensor 3 status.
        """
        result = await self._unit.read_input_registers(4204, 1)
        return result[0]
    
    async def get_CO2_sensor_3(self) -> 'int':
        """
        Gets the CO2 sensor 3.
        :return: CO2 sensor 3.
        """
        result = await self._unit.read_input_registers(4205, 1)
        return result[0]
    
    async def get_CO2_sensor_4_status(self) -> 'int':
        """
        Gets the CO2 sensor 4 status.
        :return: CO2 sensor 4 status.
        """
        result = await self._unit.read_input_registers(4206, 1)
        return result[0]
    
    async def get_CO2_sensor_4(self) -> 'int':
        """
        Gets the CO2 sensor 4.
        :return: CO2 sensor 4.
        """
        result = await self._unit.read_input_registers(4207, 1)
        return result[0]
    
    async def set_modbus_control_switch_mode(self, value: int) -> None:
        """
        Sets the Modbus control switched on register.
        :param value: 0 = Off, 1 = switch, 2 = flow rate value
        """
        return await self._unit.write_register(8000, value)
     
    async def get_modbus_control_switch_mode(self) -> None:
        """
        Gets the Modbus control switched on register.
        :return: 0 = Off, 1 = switch, 2 = flow rate value
        """
        result = await self._unit.read_holding_registers(8000, 1)
        return result[0]
    
    
    async def set_switch_position(self, value: int) -> None:
        """
        Sets the switch position register.
        :param value: 0 = Holiday, 1 = Low, 2 = Medium, 3 = High
        """
        return await self._unit.write_register(8001, value)

    async def get_switch_position(self) -> int:
        """
        Gets the switch position register.
        :return: 0 = Holiday, 1 = Low, 2 = Medium, 3 = High
        """
        result = await self._unit.read_holding_registers(8001, 1)
        return result[0]

    async def get_standby_mode(self) -> int:
        """
        Gets the standby command register (8003). Readback is the actual standby status.
        :return: 0 = Not in standby, 1 = In standby.
        """
        result = await self._unit.read_holding_registers(8003, 1)
        return result[0]

    async def set_standby_mode(self, value: int) -> None:
        """
        Sets the standby command register (8003).
        :param value: 0 = No action, 1 = Set standby, 2 = Set normal mode.
        """
        return await self._unit.write_register(8003, value)

    async def get_filter_warning_days(self) -> int:
        """
        Gets the number of days before a filter warning is raised (register 6120).
        :return: Days before filter warning (1-365).
        """
        result = await self._unit.read_holding_registers(6120, 1)
        return result[0]

    async def set_filter_warning_days(self, value: int) -> None:
        """
        Sets the number of days before a filter warning is raised (register 6120).
        :param value: Days before filter warning (1-365).
        """
        return await self._unit.write_register(6120, value)

    async def get_signal_output(self) -> int:
        """
        Gets the signal output setting register (6170).
        :return: 0 = Off, 1 = Filter warning, 2 = Error status, 3 = Filter warning and error status.
        """
        result = await self._unit.read_holding_registers(6170, 1)
        return result[0]

    async def set_signal_output(self, value: int) -> None:
        """
        Sets the signal output setting register (6170).
        :param value: 0 = Off, 1 = Filter warning, 2 = Error status, 3 = Filter warning and error status.
        """
        return await self._unit.write_register(6170, value)

    async def get_bypass_mode(self) -> int:
        """
        Gets the bypass mode override register (6100).
        :return: 0 = Automatic function, 1 = Bypass closed, 2 = Bypass open.
        """
        result = await self._unit.read_holding_registers(6100, 1)
        return result[0]

    async def set_bypass_mode(self, value: int) -> None:
        """
        Sets the bypass mode override register (6100).
        :param value: 0 = Automatic function, 1 = Bypass closed, 2 = Bypass open.
        """
        return await self._unit.write_register(6100, value)

    async def get_bypass_temperature_from_dwelling(self) -> float:
        """
        Gets the bypass-open dwelling temperature threshold (register 6101).
        :return: Temperature in degrees Celsius.
        """
        result = await self._unit.read_holding_registers(6101, 1)
        return result[0] / 10.0

    async def set_bypass_temperature_from_dwelling(self, value: float) -> None:
        """
        Sets the bypass-open dwelling temperature threshold (register 6101).
        :param value: Temperature in degrees Celsius.
        """
        return await self._unit.write_register(6101, round(value * 10))

    async def get_bypass_temperature_from_outside(self) -> float:
        """
        Gets the bypass-open outside temperature threshold (register 6102).
        :return: Temperature in degrees Celsius.
        """
        result = await self._unit.read_holding_registers(6102, 1)
        return result[0] / 10.0

    async def set_bypass_temperature_from_outside(self, value: float) -> None:
        """
        Sets the bypass-open outside temperature threshold (register 6102).
        :param value: Temperature in degrees Celsius.
        """
        return await self._unit.write_register(6102, round(value * 10))

    async def get_bypass_temperature_hysteresis(self) -> float:
        """
        Gets the bypass temperature hysteresis (register 6103).
        :return: Temperature in degrees Celsius.
        """
        result = await self._unit.read_holding_registers(6103, 1)
        return result[0] / 10.0

    async def set_bypass_temperature_hysteresis(self, value: float) -> None:
        """
        Sets the bypass temperature hysteresis (register 6103).
        :param value: Temperature in degrees Celsius.
        """
        return await self._unit.write_register(6103, round(value * 10))

    async def get_bypass_boost(self) -> int:
        """
        Gets the bypass boost register (6104).
        :return: 0 = Off, 1 = On.
        """
        result = await self._unit.read_holding_registers(6104, 1)
        return result[0]

    async def set_bypass_boost(self, value: int) -> None:
        """
        Sets the bypass boost register (6104).
        :param value: 0 = Off, 1 = On.
        """
        return await self._unit.write_register(6104, value)

    async def get_filter_dirty(self) -> bool:
        """
        Gets the filter dirty status.
        :return: True if filter is dirty, False otherwise.
        """
        result = await self._unit.read_input_registers(4100, 1)
        return result[0] == 1
    
    async def reset_filter_warning(self) -> None:
        """
        Resets the filter warning.
        """
        return await self._unit.write_register(8010, 1)
    
