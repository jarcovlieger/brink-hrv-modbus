# Hardware option 2: USB to RS485 converter (Modbus RTU)

A USB to RS485 converter plugged straight into the computer that runs Home Assistant. Home Assistant talks Modbus RTU to the HRV over the serial port of the converter. This is the cheapest option and needs no network device, but the HRV has to be within cable reach of your Home Assistant machine.

## What you need
- A USB to RS485 converter (for example one based on a CH340, CH343, FTDI or CP210x chip)
- Two-wire cable (preferably twisted pair) from the converter to the HRV

## Wiring
1. Plug the converter into a USB port of your Home Assistant machine.
2. Connect the <b>A</b> (sometimes marked <b>D+</b> or <b>485+</b>) and <b>B</b> (<b>D-</b> or <b>485-</b>) terminals of the converter to the corresponding terminals of your HRV (see chapter 1.1 of the [Brink Modbus installation instructions](https://www.brinkclimatesystems.nl/documenten/modbus-uwa2-b-uwa2-e-installation-regulations-614882.pdf)).
3. If the converter has a GND terminal and the HRV has one too, you can connect it as well. This often makes the connection more reliable over longer cables.

If the integration can't reach the HRV, try swapping A and B: manufacturers don't all label them the same way.

## Making the port available to Home Assistant
- <b>Home Assistant OS / Supervised</b>: the converter is available right after you plug it in. You'll find it under <b>Settings -> System -> Hardware -> All hardware</b>.
- <b>Home Assistant Container (Docker)</b>: pass the device into the container, for example with `--device /dev/serial/by-id/usb-...:/dev/ttyUSB0` or a `devices:` entry in your `docker-compose.yml`.
- <b>Home Assistant Core</b>: the user that runs Home Assistant needs access to the port (on most Linux distributions membership of the `dialout` group).

Prefer the stable <code>/dev/serial/by-id/...</code> path over <code>/dev/ttyUSB0</code>: the number can change after a reboot or when you plug in another USB device.

## Setting up the integration
1. Navigate to <b>Settings -> Devices & Services</b> and click <b>+ Add Integration</b>.
2. Search for <b>"Brink HRV Modbus"</b>.
3. Choose <b>Modbus RTU (serial port)</b>.
4. Pick the <b>serial port</b> of your converter. The integration suggests the first detected port that isn't used by another Brink entry yet.
5. Enter the serial settings configured on your HRV. The defaults are 19200 baud, 8 data bits, even parity, 1 stop bit.

The integration reads a register from the HRV before it creates the entry. If that fails you get "Failed to connect": check the port, the A/B wiring and the serial settings.

[Back to the README](../README.md)
