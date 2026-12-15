"""Constants for the Brink HRV Modbus integration."""

DOMAIN = "brink_ventilation"
CONF_HOST = "host"
CONF_PORT = "port"
DEFAULT_PORT = 502
DEFAULT_NAME = "Brink HRV Modbus"
DEVICE_ID = 20

CONF_CONNECTION_TYPE = "connection_type"
CONNECTION_TCP = "tcp"
CONNECTION_SERIAL = "serial"

CONF_SERIAL_PORT = "serial_port"
CONF_BAUDRATE = "baudrate"
CONF_BYTESIZE = "bytesize"
CONF_PARITY = "parity"
CONF_STOPBITS = "stopbits"

DEFAULT_BAUDRATE = 19200
DEFAULT_BYTESIZE = 8
DEFAULT_PARITY = "E"
DEFAULT_STOPBITS = 1

BAUDRATES = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]
BYTESIZES = [7, 8]
PARITIES = ["N", "E", "O"]
STOPBITS = [1, 2]
