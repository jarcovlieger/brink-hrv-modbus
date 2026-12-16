"""Device model of a Brink heat recovery ventilation unit (HRV) over Modbus.

The registers are grouped into sub-systems, each a ``Component`` of
``modbus_connection.model``. A poll reads every sub-system on its own, so one
that fails leaves the others intact, and reads contiguous registers of a
sub-system in a single request.

The library has no Home Assistant imports, so it can move to its own package.
Failed requests raise ``modbus_connection.ModbusError``.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from modbus_connection import ModbusUnit
from modbus_connection.model import (
    Component,
    Device,
    Raw,
    UpdateReport,
    gauge,
    integer,
    raw_register,
    read_optional,
    uint32,
)

# Writing 1 to this holding register resets the filter warning. It reads back
# nothing useful, so it is not part of any sub-system.
FILTER_RESET_REGISTER = 8010

# Writing 1 to this holding register resets the unit (an "appliance reset" in
# the Brink documentation).
APPLIANCE_RESET_REGISTER = 8011


class BrinkComponent(Component):
    """A Brink sub-system.

    The read plan only merges registers inside one of ``register_ranges``.
    Each range is a run of registers the Brink documents, so no request
    covers an address the unit might refuse.
    """

    def assume(self, field: str, value: Any) -> None:
        """Show a written value until the next poll reads the register back.

        For settings the unit commits with a delay: reading them straight
        after the write would still return the old value.
        """
        if field not in self.declared_fields:
            raise AttributeError(f"unknown field {field!r}")
        self._values[field] = value


# -- identity (input registers, FC04, read once) -------------------------------


def _bcd(word: int) -> str | None:
    """Return the 4 decimal digits of a BCD word, ``None`` if it is not BCD."""
    digits = f"{word:04x}"
    return digits if digits.isdigit() else None


class Identity(BrinkComponent):
    """Versions and serial number of the base module UWA2-B (4000-4005, 4010-4012).

    These never change while the unit runs, so they are read once at setup.
    """

    register_space = "input"
    register_ranges = ((4000, 4005), (4010, 4012))

    software_type_major = raw_register(4000)
    """High byte: the type as an ASCII letter (``S``); low byte: major."""
    software_minor_fix = raw_register(4001)
    """High byte: minor; low byte: fix."""
    software_build = integer(4002, signed=False)
    hardware_major_minor = raw_register(4003)
    """High byte: major; low byte: minor."""
    appliance_type = integer(4004, signed=False)
    """An internal number for the kind of unit, with no documented meaning."""
    dipswitch = integer(4005, signed=False)
    serial_1 = raw_register(4010)
    """Serial number digits 1-4, in BCD."""
    serial_2 = raw_register(4011)
    serial_3 = raw_register(4012)

    @property
    def software_version(self) -> str | None:
        """The firmware version, e.g. ``S1.01.03.0001``; ``None`` if unknown."""
        type_major, minor_fix = self.software_type_major, self.software_minor_fix
        build = self.software_build
        if type_major is None or minor_fix is None or build is None:
            return None
        software_type = chr(type_major >> 8)
        if not software_type.isalpha():
            return None
        return (
            f"{software_type}{type_major & 0xFF}"
            f".{minor_fix >> 8:02d}.{minor_fix & 0xFF:02d}.{build:04d}"
        )

    @property
    def hardware_version(self) -> str | None:
        """The board version, e.g. ``1.1``; ``None`` if unknown."""
        major_minor = self.hardware_major_minor
        if not major_minor:
            return None
        return f"{major_minor >> 8}.{major_minor & 0xFF}"

    @property
    def serial_number(self) -> str | None:
        """The 12-digit serial number; ``None`` if unknown."""
        words = (self.serial_1, self.serial_2, self.serial_3)
        if None in words or not any(words):
            return None
        digits = [_bcd(word) for word in words]
        if None in digits:
            return None
        return "".join(digits)


# -- readings (input registers, FC04) ------------------------------------------


class Ventilation(BrinkComponent):
    """Active function and the supply and exhaust fans (4020, 4030-4047)."""

    register_space = "input"
    register_ranges = (
        (4020, 4020),
        (4030, 4032),
        (4036, 4037),
        (4040, 4042),
        (4046, 4047),
    )

    active_function = integer(4020, signed=False)
    """Overall active function, 0-14; see the Modbus documentation."""

    supply_fan_status = integer(4030, signed=False)
    supply_flow_setpoint = integer(4031, signed=False)
    """Desired supply air flow, m3/h."""
    supply_flow = integer(4032, signed=False)
    """Measured supply air flow, m3/h."""
    supply_temperature = gauge(4036, 0.1, unit="°C")
    supply_humidity = integer(4037, signed=False, unit="%")

    exhaust_fan_status = integer(4040, signed=False)
    exhaust_flow_setpoint = integer(4041, signed=False)
    """Desired exhaust air flow, m3/h."""
    exhaust_flow = integer(4042, signed=False)
    """Measured exhaust air flow, m3/h."""
    exhaust_temperature = gauge(4046, 0.1, unit="°C")
    exhaust_humidity = integer(4047, signed=False, unit="%")


class Fans(BrinkComponent):
    """How the fans run: mode, pressure, mass flow and speeds.

    Registers 4021-4024, 4033-4035 and 4043-4045. A sub-system of its own
    rather than part of ``Ventilation``: a unit that refuses these registers
    then only loses these values, not the flows and temperatures.
    """

    register_space = "input"
    register_ranges = ((4021, 4024), (4033, 4035), (4043, 4045))

    control_type = integer(4021, signed=False)
    """0 = initializing, 1 = constant flow, 2 = constant PWM, 3 = off,
    4 = error, 5 = mass balance, 6 = standby."""
    ventilation_mode = integer(4022, signed=False)
    """0 = holiday, 1 = low, 2 = normal, 3 = high, 4 = auto."""
    supply_pressure = gauge(4023, 0.1, unit="Pa")
    exhaust_pressure = gauge(4024, 0.1, unit="Pa")
    supply_mass_flow = integer(4033, signed=False, unit="kg/h")
    supply_fan_speed = integer(4034, signed=False, unit="rpm")
    supply_anemometer_speed = integer(4035, signed=False, unit="rpm")
    exhaust_mass_flow = integer(4043, signed=False, unit="kg/h")
    exhaust_fan_speed = integer(4044, signed=False, unit="rpm")
    exhaust_anemometer_speed = integer(4045, signed=False, unit="rpm")


class Bypass(BrinkComponent):
    """Bypass valve state and position (4050-4051)."""

    register_space = "input"
    register_ranges = ((4050, 4051),)

    status = integer(4050, signed=False)
    """0 = initialize, 1 = open, 2 = close, 3 = open, 4 = closed."""
    position = integer(4051, signed=False)
    """Steps of the valve motor from its zero point."""


class Frost(BrinkComponent):
    """Preheater and frost protection (4060-4061, 4070-4072)."""

    register_space = "input"
    register_ranges = ((4060, 4061), (4070, 4072))

    preheater_status = integer(4060, signed=False)
    """0 = initialize, 1 = inactive, 2 = active, 3 = test mode."""
    preheater_capacity = integer(4061, signed=False, unit="%")
    frost_status = integer(4070, signed=False)
    """Frost state-machine code, 0-16; see the Modbus documentation."""
    heater_power = integer(4071, signed=False, unit="%")
    fan_reduction = integer(4072, signed=False, unit="%")
    """0 = no reduction, 100 = maximum."""


class Peripherals(BrinkComponent):
    """What is wired to the unit: switch, sensors, signal output (4080-4083, 4090)."""

    register_space = "input"
    register_ranges = ((4080, 4083), (4090, 4090))

    switch_position = integer(4080, signed=False)
    """0 = holiday, 1 = low, 2 = normal, 3 = high, 255 = invalid (more than
    one contact closed)."""
    ntc1_temperature = gauge(4081, 0.1, unit="°C")
    ntc2_temperature = gauge(4082, 0.1, unit="°C")
    rht_humidity = integer(4083, signed=False, unit="%")
    """Whole percent, like the fans' humidity (4037, 4047); the
    documentation says tenths for all three."""
    signal_output = integer(4090, signed=False)
    """0 = 0 V, 1 = 24 V."""


class Filter(BrinkComponent):
    """Filter state and the running-time counters (4100, 4113-4117)."""

    register_space = "input"
    register_ranges = ((4100, 4100), (4113, 4117))

    status = integer(4100, signed=False)
    """1 = the filter is dirty."""
    operating_hours = uint32(4113, unit="h")
    """Total running time; high word first."""
    used_hours = integer(4115, signed=False, unit="h")
    used_volume = uint32(4116)
    """Air volume through the filter; high word first."""

    @property
    def dirty(self) -> bool | None:
        """Whether the filter needs replacing; ``None`` until read."""
        status = self.status
        return None if status is None else status == 1


class Totals(BrinkComponent):
    """The air flow summed since the unit was put into use (4118-4119).

    Next to the filter counters, but a sub-system of its own: a unit that
    refuses these registers then still reports the filter state.
    """

    register_space = "input"
    register_ranges = ((4118, 4119),)

    flow = uint32(4118)
    """In the same units as ``Filter.used_volume``; high word first."""


class CO2Sensors(BrinkComponent):
    """The four optional CO2 sensors (4200-4207)."""

    register_space = "input"
    register_ranges = ((4200, 4207),)

    sensor_1_status = integer(4200, signed=False)
    sensor_1 = integer(4201, signed=False, unit="ppm")
    sensor_2_status = integer(4202, signed=False)
    sensor_2 = integer(4203, signed=False, unit="ppm")
    sensor_3_status = integer(4204, signed=False)
    sensor_3 = integer(4205, signed=False, unit="ppm")
    sensor_4_status = integer(4206, signed=False)
    sensor_4 = integer(4207, signed=False, unit="ppm")


# -- settings (holding registers, FC03 / FC06) --------------------------------


class BypassSettings(BrinkComponent):
    """When the bypass opens, and its overrides (6100-6104)."""

    register_ranges = ((6100, 6104),)

    mode = integer(6100, signed=False, writable=True)
    """0 = automatic, 1 = bypass closed, 2 = bypass open."""
    temperature_from_dwelling = gauge(6101, 0.1, writable=True, unit="°C")
    temperature_from_outside = gauge(6102, 0.1, writable=True, unit="°C")
    temperature_hysteresis = gauge(6103, 0.1, writable=True, unit="°C")
    boost = integer(6104, signed=False, writable=True)
    """0 = off, 1 = on."""


class Settings(BrinkComponent):
    """Filter warning interval and the signal output (6120, 6170)."""

    register_ranges = ((6120, 6120), (6170, 6170))

    filter_warning_days = integer(6120, signed=False, writable=True, unit="d")
    """Days before a filter warning, 1-365."""
    signal_output = integer(6170, signed=False, writable=True)
    """0 = off, 1 = filter warning, 2 = error status, 3 = both."""


class Control(BrinkComponent):
    """Modbus control of the fan position and standby (8000-8001, 8003)."""

    register_ranges = ((8000, 8001), (8003, 8003))

    mode = integer(8000, signed=False, writable=True)
    """0 = off, 1 = switch position, 2 = flow rate value."""
    switch_position = integer(8001, signed=False, writable=True)
    """0 = holiday, 1 = low, 2 = medium, 3 = high."""
    standby = integer(8003, signed=False, writable=True)
    """Reads 0 = normal, 1 = standby; write 1 = standby, 2 = normal."""


class Brink(Device):
    """A Brink HRV on one Modbus unit, polled per sub-system.

    ``async_update()`` returns an ``UpdateReport`` naming the sub-systems that
    refreshed and those that failed, keyed by the attribute names below.
    """

    READINGS = (
        "ventilation",
        "fans",
        "bypass",
        "frost",
        "peripherals",
        "filter",
        "totals",
        "co2",
    )
    SETTINGS = ("bypass_settings", "settings", "control")
    ALL = (*READINGS, *SETTINGS)

    identity: Identity | None
    """Versions and serial number, read once; ``None`` if the unit refuses them."""

    def __init__(self, unit: ModbusUnit) -> None:
        super().__init__(unit)
        self.identity = Identity(unit)
        self.ventilation = Ventilation(unit)
        self.fans = Fans(unit)
        self.bypass = Bypass(unit)
        self.frost = Frost(unit)
        self.peripherals = Peripherals(unit)
        self.filter = Filter(unit)
        self.totals = Totals(unit)
        self.co2 = CO2Sensors(unit)
        self.bypass_settings = BypassSettings(unit)
        self.settings = Settings(unit)
        self.control = Control(unit)

    async def _async_setup(self) -> None:
        """Read the identity once, before the first poll."""
        self.identity = await read_optional(Identity(self.modbus_unit))

    async def async_update(self) -> UpdateReport:
        """Read every sub-system."""
        return await self.async_poll(self.ALL)

    async def async_read_raw(self, names: Iterable[str] = ALL) -> Raw:
        """Read the named sub-systems and return their raw register values."""
        return await super().async_read_raw(names)

    async def async_set_switch_position(self, position: int) -> None:
        """Set the fan position: 0 = holiday, 1 = low, 2 = medium, 3 = high.

        The unit follows register 8001 only in switch control mode, so that
        mode is set first unless the last poll read it as set.
        """
        if self.control.mode != 1:
            await self.control.write("mode", 1)
        await self.control.write("switch_position", position)

    async def async_reset_filter_warning(self) -> None:
        """Reset the filter warning."""
        await self.modbus_unit.write_register(FILTER_RESET_REGISTER, 1)

    async def async_reset_appliance(self) -> None:
        """Reset the unit."""
        await self.modbus_unit.write_register(APPLIANCE_RESET_REGISTER, 1)
