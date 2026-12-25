# A PCB design review in five minutes

Start with [the three boards](../README.md), then use the evidence below to challenge four design decisions. The accompanying [script](../tools/walkthrough.py) reads the actual BOM, assignments and reports. It never writes a motor profile.

## 1 · The analog input

![T3 physical routing and circuit equivalent](channel.svg)

**Question.** How much of a 50 Hz signal reaches the MCU, and what else can pass?

The [compiled assignments](../All-pins.csv) and [physical geometry](../CAD/MGX-T3-F3/engineering/board.json) agree. J5.1 and R12.1 are SEC_I1. R12.2, R13.1, C11.1 and U1.8 share ADC_I1. R13.2 and J5.2 reference VMID, while C11.2 returns to GND. An ideal AC-stiff VMID is a simplifying assumption.

Let A be the sum of R12 and the source resistance, and B be R13. Small-signal gain at low frequency is B/(A+B). The resistance seen by C11 is AB/(A+B). At nominal 1.8 kΩ per resistor, 100 nF and zero source resistance, the time constant is 90 µs and the pole is 1,768 Hz.

| Input | Magnitude across 16 corners, V/V | What matters |
|---|---:|---|
| 50 Hz | 0.48575–0.50034 | Source resistance changes the scaling even in the passband |
| 1,600 Hz | 0.33988–0.38810 | Considerable energy reaches the nominal Nyquist boundary |
| 3,200 Hz | 0.21356–0.26189 | A disturbance near the sample rate could fold into the measurement band |

Corners combine independent resistor errors of ±0.1%, C11 ±10% and 0 or 100 Ω source impedance. A 3,150 Hz tone sampled uniformly at 3,200 samples/s can appear at 50 Hz. The real scan has channel skew and frame gaps. The result motivates an acquisition study with the actual transducer bandwidth, anti-alias response, ADC input settling and measured interference. Reducing bandwidth also changes phase and start response. [Sampling implementation](../Lab/firmware/acquire.h) · [RMS experiments](../engineering/Offline-review.md)

## 2 · The power layout

**Question.** What did wider traces actually buy?

For the [S1 forward path](../reports/Rails.csv), 2 A × (3.1424 − 3.0675) mΩ = 0.1498 mV at the reference copper corner. At the hot corner the forward path alone takes 8.8453 mV at 2 A. A hypothetical 4.95 V source with a 4.75 V floor and 50 mV reserved leaves 150 mV. Dividing by 2.1 A and subtracting 4.42265 mΩ leaves approximately 67.01 mΩ for everything else. This is a steady-state budget. The [repeated burst study](../reports/Burst-grid.csv) separately varies harness inductance, loop resistance, capacitance and ESR.

**Next review.** Verify the return path and module power envelope. The [return projection](../reports/Returns.csv) reports 2.246 mm of the S1 CELL5 top centreline outside bottom GND coverage. A projection cannot predict impedance. Preserve the isolated bus boundary when considering a different stack.

## 3 · The fixture

![Proposed staggered contact geometry](fixture.svg)

**Question.** Why did individually feasible probe sites collide?

The original candidate coordinates for HMI_IN and UART_TX shared the same y coordinate. Each contact fit its own metal and component envelope. Their centre spacing was only 2.44 mm. Moving the pair changed which neighbour became limiting. The [final study](../manufacturing/RX-staggered.csv) staggers both ends of four resistors plus R48.1 and checks every pair in the 14-point subset. See the [fixture algorithm](../tools/fixture.py) and the [remaining fixture gaps](../reports/Fixture.csv).

## 4 · The false-clear regression

**Question.** Can a zero current reading establish that a pump is safe to touch?

In the [old model](../reports/Stop-demand.csv), search for `I_false_zero + bypass_supply`. A bypass remains live even though the mirrors and current indication look idle. The [revised model](../reports/Stop-comparison.csv) requires evidence unavailable on the real F3 design. The hardware diagnostic cannot issue clearance. Three [negative controls](../reports/Stop-residual.csv) still defeat a proposed dual detector. Read [the allocation and limitations](../engineering/Design-review.md) before interpreting simulation counts.

## Provenance and review scope

| Origin | Examples | What to verify |
|---|---|---|
| Inherited from F2 | Three board concepts, MCU family, baseline measurement architecture and profile list | [Intake assessment](../engineering/Initial.md) |
| F3 CAD edits | Six I²C pull-ups and selected route widths | [Stream changes](../reports/CAD-delta.csv) and [Altium reports](../engineering/Altium.md) |
| AI-assisted software and analysis | Controller changes, synthetic signals, eligibility tests, motor searches, manufacturing screens and portfolio materials | [Replay](../engineering/Validation.md), code review and independent recalculation |
| Proposed only | External protection, split sensing ranges, external battery options and fixture locations | [Qualification gates](../BLOCKERS.md) |
| Outside demonstrated scope | Physical assembly, motor actuation, regulatory approval, production yield and farmer outcomes | No measured results are claimed |

The engineering plates are deterministic projections of the CAD geometry with simplified bodies and selected nets. The filter diagram is a simplified equivalent. Inspect the native files before judging pad geometry or component clearance.
