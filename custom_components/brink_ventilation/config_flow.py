"""Config flow for the Brink HRV Modbus integration."""

import logging

import voluptuous as vol
from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.components.usb import async_scan_serial_ports
from homeassistant.config_entries import ConfigFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    SerialPortSelector,
)
from modbus_connection import ModbusError

from . import create_modbus_params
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
    DEFAULT_STOPBITS,
    DEVICE_ID,
    DOMAIN,
    PARITIES,
    STOPBITS,
)
from .lib.brink import Brink

_LOGGER = logging.getLogger(__name__)

PARITY_LABELS = {"N": "None", "E": "Even", "O": "Odd"}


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

            data = {CONF_CONNECTION_TYPE: CONNECTION_TCP, **user_input}
            if await self._async_can_connect(data):
                return self.async_create_entry(title=DEFAULT_NAME, data=data)
            errors["base"] = "cannot_connect"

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

            if await self._async_can_connect(data):
                return self.async_create_entry(title=DEFAULT_NAME, data=data)
            errors["base"] = "cannot_connect"

        if user_input:
            default_port = user_input[CONF_SERIAL_PORT]
        else:
            default_port = await self._async_first_free_serial_port()
        serial_port = (
            vol.Required(CONF_SERIAL_PORT, default=default_port)
            if default_port
            else vol.Required(CONF_SERIAL_PORT)
        )

        schema = vol.Schema({
            serial_port: SerialPortSelector(),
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

    async def _async_can_connect(self, data: dict) -> bool:
        """Return whether the HRV answers on the connection the data describes."""
        try:
            async with async_get_temporary_unit(
                self.hass, create_modbus_params(data), DEVICE_ID
            ) as unit:
                report = await Brink(unit).async_update()
        except (HomeAssistantError, ModbusError):
            _LOGGER.debug("Cannot connect to the Brink HRV", exc_info=True)
            return False
        if not report.updated:
            _LOGGER.debug("The Brink HRV answered no request: %s", report.failed)
            return False
        return True

    async def _async_first_free_serial_port(self) -> str | None:
        """Return the first detected serial port no Brink entry uses yet."""
        configured = {
            entry.data.get(CONF_SERIAL_PORT) for entry in self._async_current_entries()
        }
        for port in await async_scan_serial_ports(self.hass):
            if port.device not in configured:
                return port.device
        return None
