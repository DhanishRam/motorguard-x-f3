# MotorGuard X · F3

**Agricultural pump monitoring · Three Altium PCBs · STM32G030 · Offline simulation**

[PCB screenshots](portfolio/Gallery.md) · [CAD files](CAD/README.md) · [Firmware](Lab/firmware/) · [Run the lab](Lab/README.md) · [Verification workflow](.github/workflows/review.yml)

| [S1 · Flow measurement](portfolio/Gallery.md#s1) | [T3 · Phase inputs](portfolio/Gallery.md#t3) | [RX · Gauge and controls](portfolio/Gallery.md#rx) |
|---|---|---|
| [![S1 Altium 3D assembly](portfolio/altium/S1/S1-01-3D-Isometric.png)](portfolio/altium/S1/S1-01-3D-Isometric.png) | [![T3 Altium 3D assembly](portfolio/altium/T3/T3-01-3D-Isometric.png)](portfolio/altium/T3/T3-01-3D-Isometric.png) | [![RX Altium 3D assembly](portfolio/altium/RX/RX-01-3D-Isometric.png)](portfolio/altium/RX/RX-01-3D-Isometric.png) |

**Can a pump controller tell the difference between zero measured current and an isolated motor?** A bypass and a failed current sensor made those states look identical in four simulated cases. That finding changed what the receiver reports.

MotorGuard X is a low-voltage monitoring design for agricultural pumps in India. It combines two STM32 panel designs, a portable receiver and a local simulation lab. The Altium renders show the three proposed assemblies. No board has been built or energized.

**Pre-prototype · All 30 motor profiles disabled.** The boards require conditioned, isolated inputs and independent motor protection. No fabrication, connection to a motor, deployment or field operation is authorized.

[Design walkthrough](portfolio/Walkthrough.md) · [Manufacturing study](manufacturing/README.md) · [Altium evidence](engineering/Altium.md) · [Validation](engineering/Validation.md) · [Open risks](BLOCKERS.md)

## Watch the three boards exchange data

[![Live local app with two panel streams, RX receipts and an emulated supply signal](portfolio/screenshots/three-board-lab.png)](Lab/README.md)

**Try it locally.** [Launch the app](Lab/README.md#three-board-demo), switch off the simulated S1 supply and watch the RX display line change. T3 continues to report its own state. Switch S1 back on, select T3 and repeat. All inputs come from the test fixtures.

The panel and receiver builds share a [64-byte telemetry format](engineering/Telemetry.md). The app decodes process and electrical measurements through RX WebAssembly. A separate Cortex-M0+ test runs the actual UART interrupt handlers of all three compiled images and returns the receiver's display text to the browser. There is no physical modem session or motor output.

[Read the protocol](engineering/Telemetry.md) · [UART driver](Lab/firmware/uart_link.h) · [Browser test](Lab/service/check-browser.mjs) · [Automated checks](https://github.com/DhanishRam/motorguard-x-f3/actions/workflows/review.yml)

## Explore the boards

[Explore 33 Altium screenshots](portfolio/Gallery.md) covering 3D views, schematics, component placement, copper layers and circuit details. The [Altium file index](CAD/README.md) links each board to its project, footprints, job, checks and exports.

| Board | What changes | Native source | Mechanical model |
|---|---|---|---|
| **S1** | One voltage and current pair, five process loops | [Schematic](CAD/MGX-S1-F3/01_MGX-S1-F3.SchDoc) · [PCB](CAD/MGX-S1-F3/MGX-S1-F3.PcbDoc) | [126 × 106 mm](CAD/MGX-S1-F3/MGX-S1-F3.step) |
| **T3** | Three pairs, phase sequence and imbalance checks | [Schematic](CAD/MGX-T3-F3/01_MGX-T3-F3.SchDoc) · [PCB](CAD/MGX-T3-F3/MGX-T3-F3.PcbDoc) | [126 × 106 mm](CAD/MGX-T3-F3/MGX-T3-F3.step) |
| **RX** | Display, local controls, alarms and battery monitoring | [Schematic](CAD/MGX-RX-F3/01_MGX-RX-F3.SchDoc) · [PCB](CAD/MGX-RX-F3/MGX-RX-F3.PcbDoc) | [150 × 72 mm](CAD/MGX-RX-F3/MGX-RX-F3.step) |

[Altium workspace](CAD/MotorGuard-X-F3.DsnWrk) · [295 BOM positions](BOM.csv) · [911 pin assignments](All-pins.csv) · [171 active nets](reports/Returns.csv)

## How the system fits together

The panel digitizes conditioned voltage, current and process signals. The diagnostic firmware checks their quality. A simulated link carries status to the receiver. The receiver can display an alarm or a request, but only independent external equipment can isolate the motor.

```mermaid
flowchart LR
  A["Isolated signals"] --> B["S1 or T3 panel"]
  P["Five process loops"] --> B
  B --> C["STM32 diagnostics"]
  C -. simulated telemetry .-> D["RX display and alarms"]
  E["Independent protection"] --> F["External starter and motor"]
```

| If you are reviewing… | Start here | Check against |
|---|---|---|
| Layout and power integrity | [Board changes](engineering/Hardware.md) | [Rail estimates](reports/Rails.csv) and [return paths](reports/Returns.csv) |
| Firmware and fault response | [Device code](Lab/firmware/device.c) and [stop observer](Lab/firmware/stop_observer.h) | [Emulator results](reports/arm.txt) and [fault cases](reports/Stop-comparison.csv) |
| Motor selection | [Motor register](Motor-register.csv) | [Unverified starts](review/Start-investigation.csv) |
| Assembly and inspection | [Manufacturing control plan](manufacturing/Control-plan.csv) | [Placement register](manufacturing/Routing.csv) and [stencil study](manufacturing/Stencil.csv) |

## Reproduce four decisions

From the repository root, use Python 3.11 or newer. These two commands use only the standard library and make no network requests.

```sh
python3 verify.py
python3 tools/walkthrough.py
```

For a full local replay, see [dependencies and reproduction steps](engineering/Validation.md#reproduction). The [GitHub workflow](.github/workflows/review.yml) runs the board link, browser and evidence checks on pushes to main.

After extraction, open [Dashboard.html](Dashboard.html) locally. Choose **Assembly** to change the foil thickness and yield assumptions, or **Review** to inspect a live bypass and compare battery capacity. Use [Board explorer](Board-explorer.html) to inspect individual nets. The separate [local lab](Lab/README.md) exercises simulated commands and alarms.

### 1 · Follow the current signal

![Top copper at the T3 current input beside its divider and filter circuit](portfolio/channel.svg)

J5 feeds the first current channel through R12. An equal resistor to VMID halves the small-signal voltage. C11 filters the signal before PA1. At a target 3.2 ksample/s, the nominal pole lies above the 1.6 kHz Nyquist frequency. The filter alone gives weak protection against aliasing. [Inspect the 16 corner calculations](portfolio/Walkthrough.md#1--the-analog-input).

### 2 · Account for the full power path

F3 widened 192 top-layer segments. On S1, the estimated resistance from J20 to MD1 fell from 3.1424 to 3.0675 mΩ at the reference temperature. Under a 2 A load the change saves just 0.15 mV. The [burst study](engineering/Power.md) explains why the supply and return deserve more attention than another small width change.

### 3 · Check the fixture before ordering it

![Proposed change in the RX contact positions, from 2.440 to 2.613 mm separation](portfolio/fixture.svg)

The original access study checked one probe at a time. Checking the whole RX subset revealed a spacing conflict between R3.2 and R48.1. Staggering nine proposed contact locations increases the minimum over 91 pairs without moving copper. [Review coordinates and tolerances](manufacturing/README.md#probe-access).

### 4 · Keep unsafe results visible

| Check | Evidence | Unresolved |
|---|---|---|
| Native design checks | [Three archived ERC and DRC runs](engineering/Altium.md) · zero reported violations | The configured rules leave a minimum panel clearance margin of only 6.48 µm |
| Stop feedback | [Four original false indications blocked](reports/Stop-comparison.csv) | [Three adversarial cases](reports/Stop-residual.csv) fool the proposed monitors |
| Motor fit | [4,032 synthetic start cases](reports/Start-challenges.csv) | [18 exact starting currents](review/Start-investigation.csv) remain unknown |
| Backup | [720 modeled days](reports/Endurance-summary.csv) | The compact 44.4 Wh case misses 216 of its 240 scenarios |

[![Dashboard comparing a simulated live bypass, receiver backup and motor evidence](portfolio/screenshots/review.png)](portfolio/Gallery.md#simulations)

## Evidence and attribution

- [What changed from F2](MotorGuard-X-F3-HANDOFF.md) · [Circuit and layout trade-offs](engineering/Hardware.md) · [Firmware and timing](engineering/Firmware.md)
- [Fault controls](engineering/Safety.md) · [Motor evidence](engineering/Motors.md) · [Power architecture](engineering/Design-review.md) · [INR cost assumptions](engineering/Cost.md)
- [54 user problems](reports/Traceability.csv) · [Seven options](reports/Options.csv) · [Test ledger](reports/Tests.csv) · [Review and change procedure](CONTRIBUTING.md)

F3 builds on the supplied MotorGuard X F2 design. AI assistance contributed to layout edits, code, analyses, illustrations, verification and documentation. The repository distinguishes inherited design evidence, simulations and proposed work in the [walkthrough](portfolio/Walkthrough.md). There is no independent product signoff.

Original work is reserved under the [project license](LICENSE). [Third-party terms](NOTICE.md) are preserved. [Path edits](reports/Path-edits.csv) document the sanitized review copies.
