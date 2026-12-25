# Board engineering and manufacturing review

**Engineering review only.** Three editable F3 projects passed Altium ERC and DRC. Review the [reports and independent CAM comparisons](Altium.md). ECO review, assembly signoff and physical qualification remain open.

## Design boundary

```mermaid
flowchart LR
 F[Protected external supply] --> A[J1 RAW5]
 A --> B[D1 and U2]
 B --> C[3.3 V logic and supervisor]
 F --> D[J20 separate modem feed]
 D --> M[MD1 or external variant]
 C <-->|USART2| M
 V[Isolated voltage and current sources] --> H[Dividers and VMID]
 H --> P[S1 or T3 STM32]
 L[Five isolated process transmitters] --> X[100 ohm shunts and ADS1115 pair]
 X --> P
 T[Isolated field RS485] <--> P
 P -. diagnostic observations .-> S[External supervisor required]
 S --> K[Independent rated starter and protection]
 M -. unqualified bearer .-> R[Authenticated relay model]
 R -.-> U[RX STM32 and display]
```

S1 has one voltage/current pair. T3 has three. Both require upstream, separated, conditioned signals. The PCB is unsuitable for motor power or direct line sensing. RX has no motor path. The cloud and display cannot provide safety functions. [Full pin graph](../All-pins.csv) and [component inventory](../BOM.csv) are authoritative for the candidate. NC pins remain explicit. The pad count includes unused positions.

## Actual design changes

| Board | Envelope mm | Parts / pins / vias | Wider top tracks | Smallest gap mm | Flagged nets / candidate sites |
|---|---|---|---:|---:|---:|
| S1 | 126 × 106 | 110 / 340 / 161 | 61 | 0.1814 | 28 / 23 |
| T3 | 126 × 106 | 126 / 372 / 167 | 73 | 0.1814 | 32 / 27 |
| RX | 150 × 72 | 59 / 199 / 93 | 58 | 0.1900 | 17 / 14 |

The two SCL/SDA bias resistors per board change to 2.7 kΩ, ±1% procurement target. They are R41/R42 on S1 and T3, R5/R6 on RX. Board comments, schematic fields, BOM and revision text change together. The route optimizer only increases selected top widths on CELL5, RAW5, V5 and V33. It reserves a 0.225 mm obstacle margin on new shapes, keeps pad and via centers fixed and avoids moving copper into the edge reserve. The full-board rule remains 0.175 mm. Existing panel margin above that rule is only 6.4 µm. Obtain etch capability and inspect worst coupons.

[Stream comparison](../reports/CAD-delta.csv) checked every OLE stream. Changed track records differ only in width. Pad, via, region, body and rule streams were identical. Libraries and STEP files are byte-identical. [Offline checks](../reports/native.txt) link native symbol pins, wire endpoints, labels, component IDs, patterns, pad numbers and net groups to 911 historical compiled assignments. There are 90 unused positions. The 169 injections test source, series endpoints and receivers on selected paths. F2 used a different sample of 166. Neither proves a field driver exists. The context-specific ERC pin roles are inherited.

## Return current, fabrication and assembly

* [Returns](../reports/Returns.csv) projects top trace centrelines onto native bottom GND. Bottom routed length and top gap length are separate indications. On S1, 17.665 mm of WD_PULSE and 32.932 mm of LTE_RX are off the projection. SCL uses 23.538 mm of bottom. T3 VMID has 16.046 mm off projection and 17.951 mm on bottom. These lengths do not predict impedance or crosstalk. Prioritize a continuous reference under analog and clock paths, keep the isolation split unbridged and separate modem current return from VMID. Retest with radio transmitting, long cables and simultaneous ADC conversion.
* [Bypass distances](../reports/Decoupling.csv) measure nearest like-rail pad, including enable, address and MR ties. U6.1 is ADDR. Use U6.8 for its actual supply. Panel ADC bypass distances are 5.02 mm and S1 U1.4 is 4.292 mm. Review actual loop inductance, ground vias and local high-frequency impedance. Shorten in a reroute with clearance, thermal and placement review. No artificial position change was made.
* All 77 previously unresolved combinations have [coordinates and dispositions](../reports/Fixture.csv). The screen samples 121 positions per SMD land and requires at least 0.25 mm free radius from its edges, modeled bodies and vias for a candidate. Solder fillets, contact force, mask swell, angular shadow, simultaneous probe pitch and registration remain unmodeled. Reject flagged coordinates under the limit. K0, K1, PWRKEY and both UART nets on each panel need access changes. RX needs BZ_N, PWRKEY and UART_RX. Prefer unpowered flying probe before fit or dedicated lands in a reroute. Qualify all nine TP and 85 header nets too. Preserve SWD, reset recovery and isolation during fixture design.
* STEP reimport found 887, 963 and 544 valid solids respectively. Overall height span is 17.7 mm for each. These simplified bodies omit real plug insertion, strain relief, battery, SMA cable bend, LCD panel cutout and enclosure. Require a signed stack drawing, pin-one and mating-side overlays, connector current and temperature derating, tool access, service clearance, antenna keep-out and RF measurements. No on-board antenna geometry has been qualified.
* Native distance from selected isolated bus copper to other copper on a layer is 4.2898 mm excluding U3 NC lands. This is neither creepage nor a working-voltage rating. Evaluate isolation across pads, connector, body and external harness for environment, pollution, tracking, altitude and surge. Prohibit joining ISO_GND and GND. Require upstream isolation and suppression, protected cable entry, independent fusing and polarity control. RX DS1 and U12 use RAW5 ahead of D1. CELL5 bypasses D1. No board-wide reverse or short protection claim is justified.
* [Library inventory](../reports/Footprints.csv) provides modeled dimensions. Compare [ST DS12991 Fig 34](https://www.st.com/resource/en/datasheet/stm32g030k8.pdf) with U1 0.8 mm pitch, 1.55 × 0.44 lands and 10.05 mm outer span versus example 1.2 × 0.45 and 9.8. [TI DBV0005A](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) shows 1.10 × 0.60 at 2.60 mm row spacing versus U2 1.06 × 0.61 at 2.30. [TI DGS0010A](https://www.ti.com/lit/ds/symlink/ads1115.pdf) shows 1.45 × 0.30 at 4.40 versus U5/U6 1.44 × 0.285 at 4.36. Example mismatches require heel/toe, mask and stencil review. Do not globally stretch shared packages. Remaining suffix-specific overlays are pending.
* Four layers are worth quoting for the panels. Evaluate outer components/signals, close ground, split low-voltage power and slow bottom signals with return stitching and separate bus island. Two layers remain the cost reference. An illustrative 35% premium on ₹850 is ₹297.50 per board before tooling. Buy no stack change on a guessed saving. Compare matched supplier quotes, return discontinuities, temperature and pre-compliance measurements. Preserve panel and enclosure mounting when evaluating a shared S1/T3 platform. A depopulated T3 requires strap, absent channel, test and BOM controls.

## Native review still required

Inspect the outstanding items in [the Altium review](Altium.md) and [release gates](../BLOCKERS.md). Perform a live ECO comparison on a disposable copy and review any differences individually. Keep the verified inputs together with their original exports. No production output or release is approved.
