# Following a sample from the panel to the app

[Run the lab](../Lab/README.md#three-board-demo) · [Firmware](Firmware.md) · [PCB gallery](../portfolio/Gallery.md) · [Tests](../.github/workflows/review.yml)

**Scope** · The browser is connected to three software board models. An optional second path runs three Cortex-M0+ images concurrently against scripted registers. There is no connection to a physical UART, mobile network, starter or motor. All 30 real profiles remain disabled.

![The browser shows decoded frames and the two emulated RX display messages](../portfolio/screenshots/three-board-lab.png)

## Two views of a supply failure

1. Select **North well · S1** in the local app. Clear **Pump supply**. The synthetic panel stops returning process values. A backup-powered panel can still report a supply loss.
2. The ARM bench copies just the S1 and T3 supply booleans into their virtual GPIO inputs. It does not receive the requested job, run permission or target. The RX firmware reports **S1 HOLD NO SUPPLY SIGNAL** while T3 continues to report its own supply. The browser displays the text captured from RX USART1.
3. Restore the supply. The host panel increments its epoch and invalidates outstanding confirmation. Repeat on T3. A reported supply signal never proves motor operation, a safe stop or electrical isolation.
4. Select **Disconnect RX**. The two host telemetry cards lose their values. The separate ARM bench remains visible because it has its own simulated UART path. A separate test removes ARM input for 1.5 seconds and checks both display expiry messages.

## Software paths

| Layer | App and WebAssembly | Cortex-M0+ bench |
|---|---|---|
| Source | [Synthetic process and phase samples](../Lab/service/panel.mjs), processed by S1 or T3 WebAssembly | [Device loop](../Lab/firmware/device.c), supply GPIO, uncommissioned site and retained trip |
| Transport | [Binary adapter](../Lab/service/telemetry.mjs) and [loopback TLS relay](../Lab/service/relay.mjs) | [Virtual USART2 driver](../Lab/firmware/uart_link.h) using PA2 and PA3, package pins 9 and 10 |
| Receiver | RX WebAssembly validates frames. The app displays the decoded values, quality and receipt counts. | RX firmware responds on USART2 and writes diagnostic display text on USART1. |
| Return | The relay routes the RX receipt to the current panel session. The panel accepts a match to its latest outstanding frame once. | [Scripted registers](../Lab/firmware/emulate.py) carry received bytes through IRQ 44. The harness reads the panel receipt counter. |
| Boundary | Jobs and permissions are synthetic host fixtures. Detailed events, ages, settings and job state remain in the host envelope. | Raw UART replaces the modem exclusively in the temporary virtual build. Calibrated measurements remain unavailable. No actuator backend exists. |

The **86%** value belongs to the app fixture. The **76%** value comes from the distinct emulated I²C gauge. The bench intentionally boots with an unqualified site and latched interlock. A sample trip mask of 6144 combines the sensor and interlock bits. The demo keeps these faults visible.

## MGX/1 record

All multibyte values are unsigned little-endian. The same [C validation and receipt logic](../Lab/firmware/telemetry.h) is compiled for WebAssembly and the virtual STM32 target. The host transports a single canonical Base64 record inside each status message. A receipt confirms decoding of one observation only.

| Byte offsets | Meaning | Encoding |
|---|---|---|
| 0–3 | Sync, version, length | ASCII MG, 1, 64 |
| 4 | Originating panel | 1 for S1, 2 for T3, preserved by RX |
| 5 | Flags | Bits 0–3 mean supply, backup, feedback valid and virtual ARM source. Unassigned bits must be zero. On ARM only supply and source are populated. |
| 6–7 | State and direction | Byte 6 holds host state bits, or supply and variant bits 2 and 3 on ARM. Byte 7 is 0 for status or 1 for receipt. |
| 8–19 | Epoch, sequence, sample clock | Three 32-bit words. Milliseconds are relative to the sender. |
| 20–23 | Trip mask | 32-bit field limited to 18 bits |
| 24–28 | Quality per channel | 0 missing, 1 unused tank, 2 uncalibrated, 3 stale, 4 below, 5 above, 6 good |
| 29 | RX gauge | 0–100% on a receipt or 255 for unknown. Status uses 255. |
| 30–49 | Temperature, source depth, tank, flow, pressure | Five 32-bit hundredths in °C, m, %, L/min and bar. Only quality 6 carries a measurement. A zero placeholder for other qualities must stay hidden. |
| 50–61 | V1–V3 followed by I1–I3 | Six 16-bit tenths of a volt or ampere. 65535 means unavailable. S1 fills only the first of each group. |
| 62–63 | Frame check | CRC-16/MODBUS over bytes 0–61, low byte first |

There is no command opcode in MGX/1. The TLS lab retains its separate, session-bound synthetic job channel. The app rejects disagreement between the decoded record and corresponding host fields. A lost receipt does not create a retry of a motor command. A newer observation supersedes an outstanding receipt.

## Fault behavior and limits

- The receiver keeps an independent sequence high-water mark per panel. Within an epoch it accepts only increasing sequence numbers. Lower epochs are rejected. Restart the virtual bench as a group. The bench uses epoch 1 and has no persistent session provisioning. Sequence wrap requires a new epoch or session.
- The app checks the issue time before caching or displaying a status. Its freshness window is 1,450 ms. ARM uses time since valid receipt. The UART parser discards a partial record after a 50 ms foreground gap and scans for the next sync after a bad record. Its transmitter advances by at most 16 bytes per service call. The emulator does not measure serial timing or prove CPU scheduling margins.
- CRC checks accidental corruption. The virtual UART is a trusted local test stream without sender authentication. The loopback TLS identities are temporary. The raw stream must never be exposed as a field protocol.
- Standard diagnostics retain their modem identification, SIM, signal and registration queries. The virtual UART build replaces those queries. The test does not exercise PDP context setup, a real data socket, carrier reconnection, antenna behavior, modem power peaks, real sensors or physical outputs. Those remain [open items](../BLOCKERS.md).

## Reproduce the evidence

| Test | What it verifies |
|---|---|
| [Binary vectors](../Lab/service/check-telemetry.mjs) | 1,024 single-bit changes, incorrect identity and metadata, expiry of old epochs, duplicate receipts, measurement quality and outage handling |
| [Three-processor UART test](../Lab/firmware/virtual_uart.py) | 24 status and receipt pairs. Fragmentation, dropped byte, timeout, bad CRC, repeated packet, corrupt return, supply changes and RX display expiry |
| [Receiver review](../Lab/service/check-review.mjs) | Display states, alarm and interlock behavior, denied reset, independent absent panel and receipt counters |
| [Browser journey](../Lab/service/check-browser.mjs) | Both independent supply toggles from the UI through ARM and back, host connection loss and recovery, simulated litre completion, Hindi and T3 fault recovery |
| [Full replay](../verify.py) | Rebuilds and byte-compares all three WASM and standard diagnostic ELF files, reruns the board, firmware, app and electrical studies in a temporary copy |

The [GitHub workflow](https://github.com/DhanishRam/motorguard-x-f3/actions/workflows/review.yml) runs a subset on Linux. The longer local replay includes CAD, STEP, SPICE and the additional emulation studies.
