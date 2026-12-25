# Firmware, protocol and receiver

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The new review supersedes earlier estimates where marked.

The [three-board link](Telemetry.md) adds an emulated UART configuration and a binary data path to the lab. The following describes the baseline diagnostics.

**Two environments.** [Native diagnostic](../Lab/firmware/device.c) initializes peripherals and checks inputs. S1/T3 initialize PB3 and PA15 low, inspect output state and have no actuator backend. Configuration decoding forces approval false. The synthetic decision tests use invented authorized fixtures to exercise state changes. The [loopback lab](../Lab/README.md) cannot control a motor. Never flash review binaries.

```mermaid
flowchart LR
 A[TIM3 scan] --> B[64 sample RMS and phase order]
 I[I²C sequencer] --> C[ADS1115 channels and site data]
 B --> D[20 ms diagnostic cycle]
 C --> D
 D --> E[Trace and retained trip]
 D --> G[Progress checks]
 G --> W[Watchdog signal]
 U[USART2 ISR] --> L[Diagnostic modem parser]
 R[USART1] --> T[Panel meter or RX display]
```

## Timing and storage

| Build | Flash span B | Static SRAM B | Space above static B | Largest observed stack B |
|---|---:|---:|---:|---:|
| S1 | 16,648 | 2,600 | 5,592 | 1,540 |
| T3 | 17,356 | 2,600 | 5,592 | 1,588 |
| RX | 7,760 | 2,300 | 5,892 | 548 |

These are linked diagnostic images for [STM32G030K8](https://www.st.com/resource/en/datasheet/stm32g030k8.pdf), with 64 KiB flash and 8 KiB SRAM. Measured from ELF program segments and emulator stack fill. Scripted handler contexts omit hardware stacking. Reserve additional space for nested exceptions, worst calls, future stacks and TLS. No WCET or secure boot fit claim. A full dual-slot update design is unallocated.

* HSI16 assumed, 1 ms tick. TIM3 targets one scan every 312.5 µs for 64 scans. Actual samples are sequential and there is a gap during summarization. The T3 scan order PA0, PA1, PA4, PA5, PB0, PB1 maps V1, I1, V3, I3, V2, I2. Frames are timestamped at completion. Saturation and incomplete frames cannot qualify feedback. The independent [DMA consumer](../Lab/firmware/dma_review.c) tests buffers, sequence, timestamps, overrun, clipping and channel reorder on host. The target uses polled ADC completion within the ISR. DMA arbitration, timer trigger and ping-pong buffer ownership are still open.
* The panel stops producing watchdog edges after acquisition loss. Failed captures stop TIM3 pending reset. The loop checks decision progress and burst freshness. The watchdog is not proof of sensor validity. RX only checks foreground progress. A 200 ms toggle normally gives 400 ms falling-edge spacing versus the [TPS3828](https://www.ti.com/lit/ds/symlink/tps3828.pdf) 0.9/1.6/2.5 s minimum/typical/maximum timeout. Confirm boot time, brownout, reset release, WDI loading and the supervisor response to a stuck output. Preserve 1 kΩ WDI pulldown. A failed external watchdog is a distinct fault.
* PB8/PB9 AF6 I²C1 use the inherited timing word. Confirm actual clock and filters. U5/U6 nominal addresses 0x48/0x49. Conversion readiness, mux readback, sample age, configuration limits and board/phase checks are exercised. The 0x100–0x1FF installation block is four 64-byte reads, little-endian fields, reserved words and CRC. [Configuration](../Lab/firmware/site.h) includes per-channel gains and five zero/span and engineering endpoint pairs. Missing evidence is never treated as approval.
* [Version 2 journal](../Lab/firmware/transport.c) reserves EEPROM byte offsets 512–2559, 32 pages at 64 bytes. Pages 0–7 remain untouched by writes. No automatic migration. Unknown or blank storage inhibits. Records hold five little-endian uint32 fields for sequence, trip, seconds, litres and losses, version, CRC16 and final marker. Invalidate, write body, commit marker, read back. A missing bus read rejects recovery. An in-progress 0x5A marker precedes body writes, followed by 0xA5 on commit. Dirty, unreadable and non-contiguous records inhibit recovery. A fully erased newest page or a fault before writing can still hide a new trip. Keep independent local lockout. See [recovery tests](Offline-review.md).
* [24LC256](https://www.microchip.com/en-us/product/24LC256) lists a 5 ms maximum write cycle. Three fixed 6 ms waits consume at least 18 ms before bus and readback time. This can exceed one decision period. Characterize and replace with nonblocking scheduling before field use. One changed checkpoint per minute gives 4,320 page-write operations/day, about 135 per page evenly rotated versus 2,160 on two pages. This arithmetic excludes extra trip writes, temperature, individual-cell wear and retention. No lifetime forecast. Signed migration, outage history and preserved restart timers are unresolved.

## Missed decision regression

A check after updating the decision timestamp could hide a long foreground pause. With the previous binaries both panels toggled the watchdog four times in a 650 ms observation after a 180 ms pause aligned to a confirmed edge. An initial test without phase alignment did not expose this problem. See the [original failure extracts](../reports/Stall-before.txt).

The diagnostic now tests the previous interval before replacing the timestamp. A gap greater than 100 ms inhibits further panel watchdog transitions until reset. The gate also checks acquisition age again after foreground I/O, rejecting frames aged 100 ms or more. The [emulator](../Lab/firmware/emulate.py) verifies a real prior transition in the emulation, resumed decision sequence and sampling, inactive output bits and zero additional watchdog transitions during the 650 ms observation. [Both builds passed](../reports/arm.txt). The receiver is outside this panel-specific change. Scripted time excludes hardware reset behavior, oscillator loss and actual IRQ latency. Characterize nuisance resets and recovery on the target before any release.

## Communications and software update boundary

USART2 AT probes perform SIM, signal and registration checks only. Repeated failures back off 3, 6, 12, 24, 48, 96 then 192 s, reset upon registration. AT failure handling cannot force a carrier into low power. Validate APN, data mode, operator bands, error responses, end-to-end latency and energy. USART1 handles the [meter and gateway protocol](../review/Energy.md) or RX HMI. Gateway FC04 reads ten registers starting at 0x0100. Unknown addresses default disabled.

The [host relay](../Lab/service/relay.mjs) uses mutually authenticated TLS and newline-delimited UTF-8 JSON, maximum 16,384 bytes including newline. Bind identity to the active session. Status carries pump, panel session, increasing serial, epoch, issue time and telemetry. Receiver operations start, stop and beat use session, positive increasing seq, id formed from session and sequence, operator, target pump, panel session, epoch and issued time. Issued times must not be in the future or ≥2 s old. Non-stop commands require fresh panel telemetry. Stop still requires an authenticated, current, matching session. Pending entries are bounded to 512. Replies may be DENIED, ACCEPTED or RENEWED. Acceptance is distinct from motion confirmation. Disconnection invalidates dependent requests. Discard old sessions, never queue a start.

[Offline envelope](../Lab/service/offline_record.py) is a separate host experiment. Ed25519 covers a fixed big-endian record with magic MGX3, board, 16-byte unit, kind, revision, validity interval and SHA-256 payload digest. Reject non-increasing revision and missing trusted time. Keys are ephemeral. No key is bundled. A field release would require protected provisioning, time, revocation, monotonic storage, canonical site binding, format checks, bootloader signature validation, safe staged install, boot confirmation and power-cut recovery. Neither field updater nor live credential path exists.

## Receiver

[ITEAD](https://itead.cc/product/nx4832t035-nextion-3-5-basic-series-hmi-touch-display/) lists a 480 × 320 resistive panel, 16 MB flash, 3,584 B SRAM, 5 V / 500 mA input specification and a discontinuation warning. A supply rating is not measured current. RX sends ASCII English and Roman Hindi. The [adaptive policy](Offline-review.md) requests dim=12 after 15, 10 or 8 seconds and requests dim=95 on a new switch edge or asserted alarm. UART command emission passed emulation. Brightness, watts and successful rendering remain unknown.

The [dashboard](../Dashboard.html) demonstrates English, Hindi, Telugu, Tamil, Kannada, Marathi and Bengali with draft warnings, motor selection, battery and signal indicators, optional audible cue, mute, locked start and unconfirmed stop. Browser rendering is independent of Nextion. Complex scripts require shaping, reordering, ligatures and glyph testing. If no verified runtime shaping exists, pre-render reviewed labels in the HMI build. At 16 bits per pixel, a 480 × 64 banner costs 61,440 bytes. Fifty-four such labels × seven languages cost 23,224,320 bytes before assets. Prefer cropped shared symbols, small phrase sets or separate language builds. Validate remaining flash, font IDs and screen bundles in the exact editor.

Require local-language review and outdoor tests with glare, wet hands and gloves. On the 73.44 × 48.96 mm [active area](https://cdn.nextion.tech/wp-content/uploads/2022/03/NX4832T035_dimension.pdf), 48 px is about 7.3 mm. Review larger targets and independent tactile controls. Acknowledge sound without clearing hazard state. Reject stale or wrong-motor confirmations. Give local stop absolute priority. Neither a touch key nor the remote alarm substitutes for independent isolation.
