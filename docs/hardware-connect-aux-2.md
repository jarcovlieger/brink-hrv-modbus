# Hardware option 3: Home Assistant Connect AUX-2 (Modbus RTU over a serial proxy)

The [Home Assistant Connect AUX-2](https://www.home-assistant.io/connect/aux-2) is a small ESPHome network device. With a USB to RS485 converter plugged into it, it makes the RS485 bus of your HRV available to Home Assistant over the network through ESPHome's [serial proxy](https://esphome.io/components/serial_proxy/). Use this option when your Home Assistant machine is not close to the HRV and you'd rather not configure a separate Modbus gateway.

To Home Assistant the AUX-2 port is just another serial port: the integration talks Modbus RTU to it, exactly as with a converter that is plugged in directly ([option 2](hardware-usb-rs485.md)).

## What you need
- A Home Assistant Connect AUX-2, connected to your network (PoE, or Wi-Fi with a USB-C power supply)
- A USB to RS485 converter that the AUX-2 supports (see the [ESPHome device page](https://devices.esphome.io/devices/Home-Assistant-Connect-AUX-2) for compatible adapters)
- Two-wire cable (preferably twisted pair) from the converter to the HRV
- Home Assistant 2026.10 or later (required by this integration)

Note: the built-in 3.5 mm serial ports of the AUX-2 are RS-232, not RS485. Don't connect them to the HRV directly; use a USB to RS485 converter.

## Wiring
1. Plug the USB to RS485 converter into the USB-A port of the AUX-2.
2. Connect the <b>A</b> and <b>B</b> terminals of the converter to the corresponding terminals of your HRV (see chapter 1.1 of the [Brink Modbus installation instructions](https://www.brinkclimatesystems.nl/documenten/modbus-uwa2-b-uwa2-e-installation-regulations-614882.pdf)). If the integration can't reach the HRV, try swapping A and B.

## Adding the AUX-2 to Home Assistant
1. Connect the AUX-2 to your network. Home Assistant discovers it and offers to add it through the <b>ESPHome</b> integration.
2. Make sure the serial proxy for the USB port is enabled in the AUX-2's firmware. See the [ESPHome device page](https://devices.esphome.io/devices/Home-Assistant-Connect-AUX-2) and the [serial proxy documentation](https://esphome.io/components/serial_proxy/) for the configuration.

## Setting up the integration
1. Navigate to <b>Settings -> Devices & Services</b> and click <b>+ Add Integration</b>.
2. Search for <b>"Brink HRV Modbus"</b>.
3. Choose <b>Modbus RTU (serial port)</b>.
4. Pick the <b>serial port</b> of the AUX-2 from the list. Proxied ports show up next to the local ones, with a path such as <code>esphome-hass://aux2/uart0</code>.
5. Enter the serial settings configured on your HRV. The defaults are 19200 baud, 8 data bits, even parity, 1 stop bit.

The integration reads a register from the HRV before it creates the entry. If that fails you get "Failed to connect": check that the AUX-2 is online in the ESPHome integration, and check the A/B wiring and the serial settings.

[Back to the README](../README.md)
