# Inside the three MotorGuard X boards

[Project overview](../README.md) · [S1 flow input](#s1) · [T3 current sensing](#t3) · [RX power and controls](#rx) · [Simulation results](#simulations)

The 33 Altium captures below cover three boards. Each section includes the 3D assembly, both copper layers, schematic, placement, profile and two circuit details. Select an image to inspect it at full resolution. The renders show the CAD component models. No prototype has been built.

Use the [Altium index](../CAD/README.md) to download the editable designs. The [six native ERC and DRC reports](../engineering/Altium.md) provide the rule results. The [offline explorer](../Board-explorer.html) can highlight individual components and pin assignments after download.

## S1

**Single-phase panel** · 126 × 106 mm · 110 positions · 340 pins · 66 active nets · 161 vias

[![S1 isometric Altium assembly](altium/S1/S1-01-3D-Isometric.png)](altium/S1/S1-01-3D-Isometric.png)

| 3D top | 3D underside |
|---|---|
| [![S1 top](altium/S1/S1-02-3D-Top.png)](altium/S1/S1-02-3D-Top.png) | [![S1 underside](altium/S1/S1-03-3D-Bottom.png)](altium/S1/S1-03-3D-Bottom.png) |
| **Full layout** | **Component placement** |
| [![S1 Full layout](altium/S1/S1-04-Full-Layout.png)](altium/S1/S1-04-Full-Layout.png) | [![S1 Component placement](altium/S1/S1-07-Component-Placement.png)](altium/S1/S1-07-Component-Placement.png) |
| **Top copper** | **Bottom copper** |
| [![S1 Top copper](altium/S1/S1-05-Top-Copper.png)](altium/S1/S1-05-Top-Copper.png) | [![S1 Bottom copper](altium/S1/S1-06-Bottom-Copper.png)](altium/S1/S1-06-Bottom-Copper.png) |

<details>
<summary>Inspect the schematic and side profile</summary>

[![S1 schematic sheet](altium/S1/S1-08-Schematic.png)](altium/S1/S1-08-Schematic.png)

[![S1 side elevation](altium/S1/S1-3D-Side-Profile.png)](altium/S1/S1-3D-Side-Profile.png)

</details>

### How a flow reading reaches the controller

The five process inputs run along the top of the board. The fourth, J24, receives the conditioned flow signal. J4 and J5 on the left serve a separate purpose. They carry the single-phase voltage and current signals.

| Input supply and U2 regulator | Process inputs J21 through J25 and analog converters |
|---|---|
| [![S1 Input supply and U2 regulator](altium/S1/S1-11-Power-Management.png)](altium/S1/S1-11-Power-Management.png) | [![S1 Process inputs J21 through J25 and analog converters](altium/S1/S1-12-Analog-Inputs.png)](altium/S1/S1-12-Analog-Inputs.png) |

| Point | What happens | What to question |
|---|---|---|
| J24.1 → IN_FLOW | The external transmitter supplies a nominal 4–20 mA loop signal. J24.2 shares board ground. | The input depends on upstream isolation. |
| R34 → ground | The 100 Ω shunt develops 0.4–2.0 V nominally. At 20 mA the nominal dissipation is 40 mW. | A correct shunt value alone cannot establish sensor accuracy. |
| R39 → AI_FLOW → U5.7 | A 1 kΩ series resistor feeds A3 of the ADS1115. C25 returns 100 nF to ground. | The real source impedance and converter settling affect the sampled result. |
| U5.9 and U5.10 | SDA and SCL carry the conversion to the MCU. U5 and U6 use separate address straps. | Check actual bus capacitance and the effect of simultaneous modem traffic. |

**Review the evidence** · [S1 project](../CAD/MGX-S1-F3/MGX-S1-F3.PrjPcb) · [Schematic](../CAD/MGX-S1-F3/01_MGX-S1-F3.SchDoc) · [PCB](../CAD/MGX-S1-F3/MGX-S1-F3.PcbDoc) · [BOM](../CAD/MGX-S1-F3/engineering/BOM.csv) · [Pin map](../All-pins.csv)

## T3

**Three-phase panel** · 126 × 106 mm · 126 positions · 372 pins · 74 active nets · 167 vias

[![T3 isometric Altium assembly](altium/T3/T3-01-3D-Isometric.png)](altium/T3/T3-01-3D-Isometric.png)

| 3D top | 3D underside |
|---|---|
| [![T3 top](altium/T3/T3-02-3D-Top.png)](altium/T3/T3-02-3D-Top.png) | [![T3 underside](altium/T3/T3-03-3D-Bottom.png)](altium/T3/T3-03-3D-Bottom.png) |
| **Full layout** | **Component placement** |
| [![T3 Full layout](altium/T3/T3-04-Full-Layout.png)](altium/T3/T3-04-Full-Layout.png) | [![T3 Component placement](altium/T3/T3-07-Component-Placement.png)](altium/T3/T3-07-Component-Placement.png) |
| **Top copper** | **Bottom copper** |
| [![T3 Top copper](altium/T3/T3-05-Top-Copper.png)](altium/T3/T3-05-Top-Copper.png) | [![T3 Bottom copper](altium/T3/T3-06-Bottom-Copper.png)](altium/T3/T3-06-Bottom-Copper.png) |

<details>
<summary>Inspect the schematic and side profile</summary>

[![T3 schematic sheet](altium/T3/T3-08-Schematic.png)](altium/T3/T3-08-Schematic.png)

[![T3 side elevation](altium/T3/T3-3D-Side-Profile.png)](altium/T3/T3-3D-Side-Profile.png)

</details>

### What changes when two more phases share the same outline?

Compare the lower-left corner with S1. T3 adds four conditioned inputs in the same board area. The first pair reaches PA0 and PA1, the second reaches PB0 and PB1, and the third reaches PA4 and PA5. That ordering matters when mapping samples to voltage and current pairs.

| Phase voltage and current input bank | STM32 fanout and decoupling |
|---|---|
| [![T3 Phase voltage and current input bank](altium/T3/T3-11-Three-Phase-Sensing.png)](altium/T3/T3-11-Three-Phase-Sensing.png) | [![T3 STM32 fanout and decoupling](altium/T3/T3-12-MCU-Routing.png)](altium/T3/T3-12-MCU-Routing.png) |

J5.1 connects to R12. The junction with R13 and C11 feeds U1.8 on ADC_I1. R13 returns to VMID while C11 returns to ground. With an ideal low-impedance source and a stiff midpoint, two equal 1.8 kΩ resistors give a gain of 0.5 and a Thevenin resistance of 900 Ω. The nominal pole with 100 nF is about 1.77 kHz.

**Why it matters.** At 3.2 ksample/s the Nyquist boundary is 1.6 kHz. The [corner study](Walkthrough.md) shows how much input can still reach the converter near that boundary. The first question for the next revision is how to reject out-of-band energy while preserving phase and amplitude. The [return-path analysis](../reports/Returns.csv) also flags 16.046 mm of T3 VMID top routing outside the projected bottom ground area.

**Review the evidence** · [T3 project](../CAD/MGX-T3-F3/MGX-T3-F3.PrjPcb) · [Schematic](../CAD/MGX-T3-F3/01_MGX-T3-F3.SchDoc) · [PCB](../CAD/MGX-T3-F3/MGX-T3-F3.PcbDoc) · [BOM](../CAD/MGX-T3-F3/engineering/BOM.csv) · [Analog detail](channel.svg)

## RX

**Portable receiver** · 150 × 72 mm · 59 positions · 199 pins · 31 active nets · 93 vias

[![RX isometric Altium assembly](altium/RX/RX-01-3D-Isometric.png)](altium/RX/RX-01-3D-Isometric.png)

| 3D top | 3D underside |
|---|---|
| [![RX top](altium/RX/RX-02-3D-Top.png)](altium/RX/RX-02-3D-Top.png) | [![RX underside](altium/RX/RX-03-3D-Bottom.png)](altium/RX/RX-03-3D-Bottom.png) |
| **Full layout** | **Component placement** |
| [![RX Full layout](altium/RX/RX-04-Full-Layout.png)](altium/RX/RX-04-Full-Layout.png) | [![RX Component placement](altium/RX/RX-07-Component-Placement.png)](altium/RX/RX-07-Component-Placement.png) |
| **Top copper** | **Bottom copper** |
| [![RX Top copper](altium/RX/RX-05-Top-Copper.png)](altium/RX/RX-05-Top-Copper.png) | [![RX Bottom copper](altium/RX/RX-06-Bottom-Copper.png)](altium/RX/RX-06-Bottom-Copper.png) |

<details>
<summary>Inspect the schematic and side profile</summary>

[![RX schematic sheet](altium/RX/RX-08-Schematic.png)](altium/RX/RX-08-Schematic.png)

[![RX side elevation](altium/RX/RX-3D-Side-Profile.png)](altium/RX/RX-3D-Side-Profile.png)

</details>

### Why the battery gauge and the stop button need separate reviews

| Modem header and serial routing | Local interface and display connections |
|---|---|
| [![RX Modem header and serial routing](altium/RX/RX-11-Communication.png)](altium/RX/RX-11-Communication.png) | [![RX Local interface and display connections](altium/RX/RX-12-User-Interface.png)](altium/RX/RX-12-User-Interface.png) |

- **Gauge bus.** J5 exposes V33, UPS_SCL, UPS_SDA and ground. The lines also reach U9 and the STM32 on PB8 and PB9. R5 and R6 provide the board pull-ups. Additional pulls on an external gauge would change the effective resistance. The [rise-time study](../engineering/Power.md) assumes a specific load.
- **Modem feed.** J20 carries CELL5 to MD1. In one [modeled corner](../reports/Feed.csv), a 4.95 V source, 4.75 V floor and 50 mV reserve leave 150 mV at 2.1 A. That permits 71.43 mΩ total. Subtracting the modeled hot forward copper leaves about 67 mΩ for the rest of the path. Transient behavior still needs separate evidence.
- **Stop request.** SW2 pulls STOP_N low at U1.14, PA7. This is a logic input. A communication failure can leave the load state unknown. The independent external protection system remains responsible for isolation.

**Review the evidence** · [RX project](../CAD/MGX-RX-F3/MGX-RX-F3.PrjPcb) · [Schematic](../CAD/MGX-RX-F3/01_MGX-RX-F3.SchDoc) · [PCB](../CAD/MGX-RX-F3/MGX-RX-F3.PcbDoc) · [BOM](../CAD/MGX-RX-F3/engineering/BOM.csv) · [Receiver logic](../Lab/firmware/runtime.c) · [Input tests](../Lab/firmware/interaction.c)

## Simulations

### What crosses the board link?

[![Working app showing both telemetry streams and RX display messages](screenshots/three-board-lab.png)](../engineering/Telemetry.md)

The browser shows decoded WebAssembly frames above the RX messages from three separate ARM emulators. The 86% and 76% gauges are intentionally different simulated inputs. Select **Pump supply** for either panel and compare the supply signal with the other board. [Run the demo](../Lab/README.md).

### Dashboard studies

Download the repository and open **Dashboard.html** locally to reproduce these views. GitHub displays the HTML source. The dashboard uses embedded review data and has no connection to equipment.

### What should an operator see after a loss of contact?

| Review → bypass with a false zero | Receiver → Offline |
|---|---|
| [![Simulated bypass preserves an energy path despite zero indicated current](screenshots/review.png)](screenshots/review.png) | [![Receiver reports no signal, unknown state and a locked start](screenshots/receiver.png)](screenshots/receiver.png) |

The earlier logic gave four false indications across 576 cases. The revised observer withholds the indication in all four. [Three additional counterexamples](../reports/Stop-residual.csv) still fool the proposed monitoring scheme. F3 leaves isolation unverified throughout. Inspect the [observer implementation](../Lab/firmware/stop_observer.h) and [fault comparison](../reports/Stop-comparison.csv).

### Why can the same nominal battery give different answers?

[![Power tab with five duty estimates and a repeated burst study](screenshots/power.png)](screenshots/power.png)

The Power tab shows an earlier fixed-duty calculation. Its retry example gives 25.8 h. The Review tab uses a different degraded-capacity model and shows 17.95 h for its default weak-network example. Compare the [original assumptions](../reports/Power.csv) with the [720 modeled days](../reports/Endurance.csv). Only 24 of the 240 compact-pack cases cover the full day. No pack has been qualified.

### Which manufacturing choice changes the result?

[![Assembly dashboard showing the stencil screen, modeled yield and proposed probe spacing](screenshots/assembly.png)](screenshots/assembly.png)

In **Assembly**, keep T3 and 25 µm edge inset selected. Change the foil from 180 to 150 µm. The aperture count below the project's area-ratio threshold drops from 20 of 277 to zero. The thinner foil also reduces theoretical paste volume. The [manufacturing study](../manufacturing/README.md) records both effects, the proposed inspection and the remaining access problems.

## Recreate the software views

From the repository root with Chrome and the [pinned Playwright package](../requirements.txt) installed, run the [capture script](../tools/gallery.py) in an isolated browser context.

```sh
python3 -B tools/gallery.py ../f3-captures
```

The Altium captures are supplied originals. This script reproduces the four dashboard views and nine optional viewer exports. It checks the selected board and a named net on each explorer page. It saves 13 PNGs outside the checked tree. Font and browser versions can change the pixels. [Review procedure](../CONTRIBUTING.md) · [Native checks](../engineering/Altium.md) · [Open decisions](../BLOCKERS.md)
