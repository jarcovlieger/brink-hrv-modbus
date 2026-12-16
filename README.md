[![hacs_badge](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

[![GitHub Release](https://img.shields.io/github/release/jarcovlieger/brink-hrv-modbus.svg?style=for-the-badge&color=blue)](https://github.com/jarcovlieger/brink-hrv-modbus/releases) 

# Brink HRV Modbus Integration
Home Assistant integration to connect your Brink HRV (Heat Recovery Ventilation, in Dutch: WTW / warmteterugwinning) to Home Assistant via Modbus TCP or Modbus RTU (serial). Everything runs locally: no cloud account and no Brink Home gateway needed.

🇳🇱 *Brink WTW koppelen aan Home Assistant? Deze integratie leest en bedient je Brink WTW lokaal via Modbus, met een Modbus-gateway, een USB-RS485-converter of een Home Assistant Connect AUX-2.*

<img width="600" alt="Brink_HRA_Entities" src="https://github.com/user-attachments/assets/a7581b0e-e18c-4be7-b3d0-43c064742095" />


## Hardware Setup
The HRV speaks Modbus RTU over RS485. There are three ways to connect it to Home Assistant. Pick the one that fits your situation and follow its guide:

| Option | Connection type | When to use it |
|---|---|---|
| 1. [Modbus gateway](docs/hardware-modbus-gateway.md) | Modbus TCP | An RS485-to-Ethernet gateway next to the HRV, Home Assistant anywhere on your network |
| 2. [USB to RS485 converter](docs/hardware-usb-rs485.md) | Modbus RTU (serial port) | A converter plugged straight into your Home Assistant machine, which is within cable reach of the HRV |
| 3. [Home Assistant Connect AUX-2](docs/hardware-connect-aux-2.md) | Modbus RTU (serial port) | A USB to RS485 converter in a Connect AUX-2, which makes the port available to Home Assistant over the network |

## Installation
This integration requires Home Assistant 2026.10.0 or newer. To install it, follow these steps:

#### HACS installation
[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jarcovlieger&repository=brink-hrv-modbus&category=integration)

1. Go to the [HACS](https://hacs.xyz) panel
2. Search for 'Brink HRV Modbus'
3. Open it and click 'Download'
4. Restart Home Assistant

#### Manual installation
1. Copy the `custom_components/brink_ventilation` folder of this repository into the `custom_components` folder of your Home Assistant configuration
2. Restart Home Assistant

## Setup
1. Navigate to <b>Settings -> Devices & Services</b>
2. Click on <b>+ Add Integration</b>
3. Search for <b>"Brink HRV Modbus"</b>
4. Choose how your HRV is connected:
   - <b>Modbus TCP</b>: for a [Modbus gateway](docs/hardware-modbus-gateway.md). Enter the <b>IP</b> of your Modbus gateway and its <b>port</b>.
   - <b>Modbus RTU (serial port)</b>: for a [USB to RS485 converter](docs/hardware-usb-rs485.md) or a [Home Assistant Connect AUX-2](docs/hardware-connect-aux-2.md). Pick the <b>serial port</b> and enter the serial settings configured on your HRV (baud rate, data bits, parity, stop bits). The defaults are 19200 baud, 8 data bits, even parity, 1 stop bit.
5. Fill in the parameters of the chosen connection type (see below) and click <b>Submit</b>. The integration reads the HRV before it creates the entry; if the HRV does not answer you get "Failed to connect" and can correct the values.

### Setup parameters

#### Modbus TCP

| Parameter | Required | Default | Description |
|---|---|---|---|
| Host | Yes | | Hostname or IP address of the Modbus TCP gateway that is connected to the HRV. Each host can be set up once. |
| Port | No | 502 | TCP port the gateway listens on for Modbus TCP. |

#### Modbus RTU (serial port)

| Parameter | Required | Default | Description |
|---|---|---|---|
| Serial port | Yes | First detected port not used by another Brink entry | The serial port of the USB to RS485 converter, or a port shared over the network by a serial proxy (for example `esphome-hass://aux2/uart0` for a Connect AUX-2). Each serial port can be set up once. |
| Baud rate | Yes | 19200 | Must match the baud rate configured on the HRV. One of 1200, 2400, 4800, 9600, 19200, 38400, 57600 or 115200. |
| Data bits | Yes | 8 | Must match the data bits configured on the HRV: 7 or 8. |
| Parity | Yes | Even | Must match the parity configured on the HRV: None, Even or Odd. |
| Stop bits | Yes | 1 | Must match the stop bits configured on the HRV: 1 or 2. |

The integration talks to Modbus device address 20, the default address of the Brink HRV. It is not a setup parameter, so leave the address on the HRV at 20.

These parameters can't be changed after setup. To use other values, delete the integration entry (see [Removal](#removal)) and add it again. The integration has no further options.

## Removal
1. Navigate to <b>Settings -> Devices & Services</b>
2. Find the <b>Brink HRV Modbus</b> integration and select <b>Delete</b>

This removes the config entry and all of its entities from Home Assistant. No steps are needed on the Modbus gateway, the RS485 converter or the HRV unit itself — removing the integration doesn't change any settings on the device.

## Documentation
[modbus-uwa2-b-uwa2-e-installation-regulations-614882.pdf](https://www.brinkclimatesystems.nl/documenten/modbus-uwa2-b-uwa2-e-installation-regulations-614882.pdf)

## Development
Want to work on this integration? See [DEVELOPMENT.md](DEVELOPMENT.md) for the dev container setup and how to run a local Home Assistant test instance.

## Tested devices
- Brink Flair 300

Is the integration working (or not working) with another Brink model? Please [open an issue](https://github.com/jarcovlieger/brink-hrv-modbus/issues) with the model name, so it can be added to this list.
