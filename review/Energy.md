# Energy monitoring on S1 and T3

## Meter interface

The panel targets implement the read-only import-energy register shared by the [SDM120 Modbus protocol](https://www.eastroneurope.com/images/uploads/products/protocol/SDM120-MODBUS_Protocol.pdf) and [SDM630 Modbus protocol](https://eastroneurope.com/images/uploads/products/protocol/SDM630_MODBUS_Protocol.pdf). These are candidate protocols. Meter model, installation rating and firmware revision remain unconfirmed.

The [transaction driver](../Lab/firmware/meter_uart.h) uses USART1 at 19200 8N1 and PA8 for the isolated transceiver direction. It expects a single master and one addressed meter configured for that format. Address zero disables polling at boot. The emulator sets a temporary station address in RAM. No device provisioning is performed. A configured station from 1 to 247 receives a function 04 request for two registers beginning at 0x0048, reference 30073. The payload is high-word-first IEEE 754 import kWh. No Modbus writes are implemented.

## Measurement quality

The [decoder](../Lab/firmware/meter.h) checks station, function, byte count, length, CRC and reading representation. It converts the cumulative register to integer mWh. This storage scale does not increase the meter resolution. A timeout at 250 ms, UART fault, interrupted frame, meter rollback, missing flow, changed gap counter or excessive sample interval breaks the baseline. A station change also clears accumulated paired history.

The quantity available to firmware is total matched energy divided by total matched volume, scaled to thousandths of kWh per cubic metre. It excludes zero-delivery intervals and suppresses output without fresh matched water. The service and firmware maintain separate data until an authenticated device transport is provisioned. A site with other loads on the same meter cannot attribute the result to the pump alone.

## Verification

[Native tests](../Lab/firmware/test_meter.c) check frame construction, corrupt data, nonfinite and negative values, accumulation, zero volume and resets. [ARM emulator output](../reports/arm.txt) records the scripted 1.5 kWh response and timeout on both panels. Neither case grants a motor permit. See [build output](../reports/build.txt). The emulator checks software behavior only. Serial timing, wiring, transceiver operation and meter accuracy remain unmeasured.


## Optional field gateway

The remaining six module functions share a proposed [gateway interface](../Lab/firmware/field.h). This is a MotorGuard integration specification. A third-party device needs a matching adapter or an agreed register map. The meter and gateway require distinct Modbus addresses. Both are disabled at boot. A conflict invalidates both sources.

The gateway returns ten consecutive unsigned 16-bit registers, big-endian, starting at address 0x0100 via function 04. The entire snapshot must be coherent.

| Offset | Contents |
| --- | --- |
| 0 | Version marker 0x4D01 |
| 1 | Sequence increasing modulo 65536. Reject duplicates and backward jumps. |
| 2 | Valid bits 0 through 5 for tamper, vibration, capacitance, weather, sand and valves respectively. |
| 3 | Flags in bits 0 through 4 for loop closed, valve communications healthy, A open, B open and sand-specific measurement. |
| 4 | Vibration RMS in hundredths of mm/s |
| 5 | Capacitance in tenths of a microfarad, S1 only |
| 6 and 7 | Soil moisture and rain probability in hundredths of a percent |
| 8 | Sand concentration in mg/L |
| 9 | Age of the oldest valid source in milliseconds |

The controller adds elapsed time since the request and discards readings at one second. Soil and rain advice never authorizes a start. Sand requires a specific measurement. Zone feedback requires a healthy link and exactly the selected valve open. If a zone is configured, loss of that proof removes the controller interlock. The external powered controller owns valve actuation. No valve command or Modbus write is sent.

The [host checks](../Lab/firmware/test_meter.c) exercise both routes, simultaneous open valves, sequence wrap, data age, integrity failures and S1-only capacitor behavior. The ARM tests inject a gateway reply at a separate station after meter polling. A deployed gateway, validated sensor thresholds and per-site module selection remain outstanding.
