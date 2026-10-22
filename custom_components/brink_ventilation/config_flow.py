"""Config flow for the Brink HRV Modbus integration."""

import glob

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from pymodbus.exceptions import ConnectionException
from serial.tools.list_ports import comports
from .const import (
    BAUDRATES,
    BYTESIZES,
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_HOST,
    CONF_PARITY,
    CONF_PORT,
    CONF_SERIAL_PORT,
    CONF_STOPBITS,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
    DEFAULT_BAUDRATE,
    DEFAULT_BYTESIZE,
    DEFAULT_NAME,
    DEFAULT_PARITY,
    DEFAULT_PORT,
    DEFAULT_SERIAL_PORT,
    DEFAULT_STOPBITS,
    DEVICE_ID,
    DOMAIN,
    PARITIES,
    STOPBITS,
)
from .lib.brink import Brink


PARITY_LABELS = {"N": "None", "E": "Even", "O": "Odd"}

# Globs matched in addition to pyserial's own sysfs-based comports() scan, which
# finds nothing in many Docker setups where /dev/ttyUSB0 is passed through but
# /sys/class/tty/.../device is not.
SERIAL_DEVICE_GLOBS = ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/serial/by-id/*")


def _list_serial_ports() -> list[dict[str, str]]:
    """Known serial ports, merging pyserial's scan with a plain /dev glob."""
    ports = {port.device: str(port) for port in comports()}
    for pattern in SERIAL_DEVICE_GLOBS:
        for device in glob.glob(pattern):
            ports.setdefault(device, device)
    return [{"value": device, "label": label} for device, label in ports.items()]


def _select(options: list, labels: dict[str, str] | None = None) -> SelectSelector:
    """A dropdown over the given options (the selector only handles strings)."""
    select_options = (
        [{"value": str(option), "label": labels[str(option)]} for option in options]
        if labels
        else [str(option) for option in options]
    )
    return SelectSelector(
        SelectSelectorConfig(
            options=select_options,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


class BrinkHraModbusConfigFlow(ConfigFlow, domain=DOMAIN):
    async def async_step_user(self, user_input=None):
        """Let the user pick how the HRV is connected."""
        return self.async_show_menu(
            step_id="user", menu_options=[CONNECTION_TCP, CONNECTION_SERIAL]
        )

    async def async_step_tcp(self, user_input=None):
        """Configure a Modbus TCP connection (via an RS485-to-Ethernet gateway)."""
        errors: dict[str, str] = {}

        if user_input:
            self._async_abort_entries_match({CONF_HOST: user_input[CONF_HOST]})

            brink = None
            try:
                brink = await Brink.initialize(
                    user_input[CONF_HOST], user_input[CONF_PORT], DEVICE_ID
                )
            except ConnectionException:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=DEFAULT_NAME,
                    data={CONF_CONNECTION_TYPE: CONNECTION_TCP, **user_input},
                )
            finally:
                if brink is not None:
                    brink.close()

        schema = vol.Schema({
            vol.Required(CONF_HOST): str,
            vol.Optional(CONF_PORT, default=DEFAULT_PORT): int
        })

        return self.async_show_form(
            step_id=CONNECTION_TCP,
            data_schema=schema,
            errors=errors,
        )

    async def async_step_serial(self, user_input=None):
        """Configure a Modbus RTU connection (directly over a serial port)."""
        errors: dict[str, str] = {}

        if user_input:
            self._async_abort_entries_match(
                {CONF_SERIAL_PORT: user_input[CONF_SERIAL_PORT]}
            )

            data = {
                CONF_CONNECTION_TYPE: CONNECTION_SERIAL,
                CONF_SERIAL_PORT: user_input[CONF_SERIAL_PORT],
                CONF_BAUDRATE: int(user_input[CONF_BAUDRATE]),
                CONF_BYTESIZE: int(user_input[CONF_BYTESIZE]),
                CONF_PARITY: user_input[CONF_PARITY],
                CONF_STOPBITS: int(user_input[CONF_STOPBITS]),
            }

            brink = None
            try:
                brink = await Brink.initialize_serial(
                    data[CONF_SERIAL_PORT],
                    data[CONF_BAUDRATE],
                    data[CONF_BYTESIZE],
                    data[CONF_PARITY],
                    data[CONF_STOPBITS],
                    DEVICE_ID,
                )
            except ConnectionException:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title=DEFAULT_NAME, data=data)
            finally:
                if brink is not None:
                    brink.close()

        port_options = await self.hass.async_add_executor_job(_list_serial_ports)

        schema = vol.Schema({
            vol.Required(
                CONF_SERIAL_PORT,
                default=(user_input or {}).get(CONF_SERIAL_PORT, DEFAULT_SERIAL_PORT),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=port_options,
                    mode=SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                    sort=True,
                )
            ),
            vol.Required(CONF_BAUDRATE, default=str(DEFAULT_BAUDRATE)): _select(BAUDRATES),
            vol.Required(CONF_BYTESIZE, default=str(DEFAULT_BYTESIZE)): _select(BYTESIZES),
            vol.Required(CONF_PARITY, default=DEFAULT_PARITY): _select(PARITIES, PARITY_LABELS),
            vol.Required(CONF_STOPBITS, default=str(DEFAULT_STOPBITS)): _select(STOPBITS),
        })

        return self.async_show_form(
            step_id=CONNECTION_SERIAL,
            data_schema=schema,
            errors=errors,
        )
