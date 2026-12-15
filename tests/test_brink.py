"""Unit tests for the Brink register map."""

import pytest
from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit

from custom_components.brink_ventilation.lib.brink import Brink


@pytest.mark.parametrize(
    ("method_name", "address"),
    [
        ("get_supply_fan_flow_setpoint", 4031),
        ("get_supply_fan_flow", 4032),
        ("get_exhaust_fan_flow_setpoint", 4041),
        ("get_exhaust_fan_flow", 4042),
        ("get_active_function", 4020),
    ],
)
async def test_input_register_getter_reads_unscaled_value(
    brink_unit: MockModbusUnit, method_name: str, address: int
) -> None:
    """Flow registers are already whole m3/h, unlike temperature registers."""
    brink_unit.input[address] = 350

    assert await getattr(Brink(brink_unit), method_name)() == 350


async def test_supply_temperature_is_scaled_to_degrees(
    brink_unit: MockModbusUnit,
) -> None:
    brink_unit.input[4036] = 215

    assert await Brink(brink_unit).get_supply_fan_temperature() == 21.5


async def test_operating_hours_combines_two_registers(
    brink_unit: MockModbusUnit,
) -> None:
    brink_unit.input[4113] = [1, 2]

    assert await Brink(brink_unit).get_operating_hours() == (1 << 16) | 2


@pytest.mark.parametrize(
    ("method_name", "address"),
    [("get_bypass_mode", 6100), ("get_bypass_boost", 6104)],
)
async def test_holding_register_getter_reads_value(
    brink_unit: MockModbusUnit, method_name: str, address: int
) -> None:
    brink_unit.holding[address] = 2

    assert await getattr(Brink(brink_unit), method_name)() == 2


@pytest.mark.parametrize(
    ("method_name", "address"),
    [("set_bypass_mode", 6100), ("set_bypass_boost", 6104)],
)
async def test_holding_register_setter_writes_value(
    brink_unit: MockModbusUnit, method_name: str, address: int
) -> None:
    await getattr(Brink(brink_unit), method_name)(1)

    assert brink_unit.holding[address] == 1


@pytest.mark.parametrize(
    ("method_name", "address"),
    [
        ("get_bypass_temperature_from_dwelling", 6101),
        ("get_bypass_temperature_from_outside", 6102),
        ("get_bypass_temperature_hysteresis", 6103),
    ],
)
async def test_bypass_temperature_getter_scales_to_degrees(
    brink_unit: MockModbusUnit, method_name: str, address: int
) -> None:
    brink_unit.holding[address] = 220

    assert await getattr(Brink(brink_unit), method_name)() == 22.0


@pytest.mark.parametrize(
    ("method_name", "address"),
    [
        ("set_bypass_temperature_from_dwelling", 6101),
        ("set_bypass_temperature_from_outside", 6102),
        ("set_bypass_temperature_hysteresis", 6103),
    ],
)
async def test_bypass_temperature_setter_writes_scaled_value(
    brink_unit: MockModbusUnit, method_name: str, address: int
) -> None:
    await getattr(Brink(brink_unit), method_name)(22.5)

    assert brink_unit.holding[address] == 225


async def test_failed_request_raises_modbus_error(brink_unit: MockModbusUnit) -> None:
    brink_unit.fail_requests(ModbusConnectionError("no answer"))

    with pytest.raises(ModbusConnectionError):
        await Brink(brink_unit).get_supply_fan_status()
