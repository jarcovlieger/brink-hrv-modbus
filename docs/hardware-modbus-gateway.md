# Hardware option 1: Modbus gateway (Modbus TCP)

An RS485-to-Ethernet gateway sits next to the HRV and makes it reachable on your network over Modbus TCP. Use this option when your Home Assistant machine is not close to the HRV.

I'm using the [Waveshare RS485 to RJ45 Ethernet Module](https://www.waveshare.com/rs485-to-eth-b.htm?sku=23273), but any Modbus gateway that converts Modbus TCP to Modbus RTU should work.

<img width="100%" alt="brink-modbus-hardware-setup" src="https://github.com/user-attachments/assets/c97c82cb-86f1-40b0-8bbb-cf66a5bbaeda" />

## What you need
- A Modbus TCP to RS485 gateway, for example the Waveshare RS485 to RJ45 Ethernet Module
- A power supply for the gateway
- A network cable to your router or switch
- Two-wire cable (preferably twisted pair) from the gateway to the HRV

## Wiring and configuration
1. Connect your Modbus gateway to the same network as your Home Assistant instance.
2. Connect the <b>RS485A</b> and the <b>RS485B</b> terminals of the gateway to the corresponding terminals of your HRV (see chapter 1.1 of the [Brink Modbus installation instructions](https://www.brinkclimatesystems.nl/documenten/modbus-uwa2-b-uwa2-e-installation-regulations-614882.pdf)).
3. Look up the IP address of your Modbus gateway. You can usually find it by logging in to your router.
4. In your web browser, go to the IP address of your Modbus gateway and log in (by default there is no password, so just press 'login').
5. Check the settings below and submit them. The serial settings of the gateway must match those of the HRV (by default 19200 baud, 8 data bits, even parity, 1 stop bit).
   <img width="100%" alt="Waveshare gateway settings" src="https://github.com/user-attachments/assets/a2fb25c3-b146-483c-9349-e09ff10301e0" />
6. Note down the <b>device IP address</b> and <b>device port</b>. You need them when you set up the integration.

Tip: give the gateway a fixed IP address (or a DHCP reservation in your router), so the integration keeps finding it.

## Setting up the integration
1. Navigate to <b>Settings -> Devices & Services</b> and click <b>+ Add Integration</b>.
2. Search for <b>"Brink HRV Modbus"</b>.
3. Choose <b>Modbus TCP (RS485 gateway on the network)</b>.
4. Enter the <b>IP address</b> of the gateway as host and its <b>port</b> (default 502).

The integration reads a register from the HRV before it creates the entry. If that fails you get "Failed to connect": check the IP address, the port, the A/B wiring and the gateway's serial settings.

[Back to the README](../README.md)
