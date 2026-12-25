# Electrical decision record

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The new review supersedes earlier estimates where marked.

[Latest firmware, evidence and operating limits](Offline-review.md)

[69 original screens](../reports/Stress.csv) retain their original assumptions and status. Matching solely the implemented bias change moves 31 exceptions to 28. Do not average away exceptions, interpret these counts as failure rates or count proposed architecture changes as fitted parts.

**Bus.** With 0.8473 RC for 30–70% rise, 2.7 kΩ +1% and 400 pF give 924 ns. The simulated rise was 923.93 ns. At 3.45 V and −1% the ideal low-state current is 1.29 mA per line before parallel pulls. Standard mode at or below 100 kHz is the target. Fast mode needs ≲130 pF for a 300 ns screen. Check actual pull-ups at J5, sink limits, rise, setup and hold at every endpoint including powered-off states. [TI SLVA689](https://www.ti.com/lit/an/slva689/slva689.pdf)

**Thermal and headroom.** At 4.75 V less 0.45 V assumed diode loss, U2 has 1 V nominal headroom. The [TLV755P](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) DBV table gives 100.8 K/W on the evaluation board versus 231.1 on the JEDEC board. Neither is the assembled application. The [thermal sweep](../reports/Thermal.csv) includes F2's 180 sensitivity. At 5.25 V less 0.15 V and 60 °C, 120 mA projects about 110.03 °C at 231.1 K/W. The [updated thermal screen](Offline-review.md) with reserve limits the 3.3 V study to 93 mA at 60 °C and 65 mA at 75 °C in the highest-loss corner. Keep radio and display off U2. Evaluate a buck front end if the load cannot be bounded. Require effective input and output capacitance above 0.47 µF with margin after DC bias, tolerance, temperature and aging. Nominal 2.2 and 4.7 µF do not prove this. Stability and startup under real load require part curves, impedance and vendor model or bench evidence. No loop-gain result is claimed.

**Routing.** [Rail estimates](../reports/Rails.csv) use 1.724×10⁻⁸ Ω m, 35 µm at 20 °C, then 30 µm at 80 °C with 0.00393/K. J20 to MD1 forward resistance falls from 3.1424 to 3.0675 mΩ on S1/RX and 2.9719 on T3. Hot 2 A forward drops are 8.85 and 8.57 mV. The final 1.05 mm neck remains. Other rail sums include branches and cannot be treated as point-to-point losses. A 1.6 mm barrel, 0.30 mm finished bore and 20 µm assumed plating imply about 1.46 mΩ at 20 °C using a thin-wall approximation, or 5.85 mW at 2 A. This is not an ampacity rating. Confirm plating, junction temperature and current distribution. The screened CELL5 path stays on top.

**Transient.** Five [ngspice cases](../reports/Spice.csv) use a 0.1 to 2.1 A pulse, 1 µs edges, 1 ms plateau, ideal source and explicit harness R/L and ESR. No SIM7600 carrier peak waveform or regulator loop model was available. A 22 µF case bottoms at 4.551 V. At 11 µF it reaches 4.388 V and rebounds above 5.35 V. A proposed external branch with 680 µF effective, 25 mΩ ESR, 45 mΩ loop and 0.3 µH reaches 4.906 V from 5 V but only 4.656 V from 4.75 V. Do not substitute 680 µF on C20's footprint. Review inrush, load switching and upstream stability. Require a verified source at the connector under burst, controlled enable, valid rails before UART drive, low-voltage lockout with hysteresis and local rearm. The 4.75 V floor is provisional. [Waveshare modem](https://www.waveshare.com/product/raspberry-pi/sim7600g-h-4g-module.htm)

### Repeated modem bursts

The [108-case ngspice grid](../reports/Burst-grid.csv) models three pulses from 0.1 to 2.1 A, each with 1 µs edges and a 1 ms plateau every 2 ms. A DC operating point initializes the series path. The grid covers 30/45/60 mΩ total loop resistance, 0.15/0.30/0.60 µH, and 10/25/40 mΩ ESR. All bounds are engineering assumptions. An ideal source varying between cases from 4.95 to 5.05 V and a 4.75–5.25 V screening window are provisional. The linear model translates the 5 V traces by ±50 mV. [Sixteen direct low/high repeats](../reports/Burst.txt) at 0.05 µs maximum step agreed within 1 mV with the translated 0.2 µs runs.

| Effective capacitance | Cases within screen | Worst low / high V | Smallest margin |
|---:|---:|---:|---:|
| 22 µF | 9/27 | 4.59958 / 5.31577 | −150.42 mV |
| 220 µF | 27/27 | 4.81040 / 5.09514 | 60.40 mV |
| 470 µF | 27/27 | 4.82400 / 5.06647 | 74.00 mV |
| 680 µF | 27/27 | 4.82400 / 5.06584 | 74.00 mV |

The smallest passing grid choice was 220 µF effective. Evaluate 470 µF on the separate protected feed for extra margin. At 60 mΩ the steady 2.1 A loss is 126 mV, explaining why 680 µF brings little further low-side benefit here. At 4.75 V input there is no steady drop budget. The [example circuit](spice/Repeated.cir) excludes startup, ESL, protection, dynamic regulation and current limiting. Confirm real tolerances, hot wiring, inrush, carrier ratings and measured duty before changing the design. No change to C20, the component budget or the 28 outstanding stress cases follows from this model.

**Loop fault.** 100 Ω +0.1% gives 2.402 V at 24 mA, 3.504 V at 35 mA and 5.005 V at 50 mA. The latter dissipates 250 mW. The [ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf) analog absolute ceiling is VDD+0.3 V. The ±4.096 V PGA setting does not override it. A powered transmitter into an unpowered ADC is also unsafe. Require independently limited and isolated inputs, off-state disconnect or bounded clamps, no rail backfeed, reverse fault protection and invalidation of stale, implausible, flat and wrong-channel data. An open wire and a short across a shunt can both appear low. Do not distinguish cause from one sample.

**Sensing.** The [uniform sensitivity draws](../reports/MonteCarlo.csv) use a fixed seed, independent resistor ±0.1%, C ±10%, 0–100 Ω CT source, ideal VT source, 25–60 °C, 100.8–231.1 K/W, 40–200 mA, 4.75–5.25 V and 0.15–0.45 V drop. No distribution is empirical. The separate [frequency study](../reports/Frequency.csv) found up to 59.67 counts error at 900 fundamental RMS counts. A bias plus fundamental/third/fifth least-squares fit reduced peak error to 3.49 counts in that sweep with a supplied frequency within ±0.2 Hz. This is a host experiment. Harmonics beyond the fit, fast load changes, noise, sampling skew and a real frequency estimate remain open. Retain the independent meter for energy.

## RX backup decision

[Power budget](../reports/Power.csv) uses nominal Wh × accessible fraction × retention × conversion efficiency divided by mean load. For the common 44.4 Wh, 80%, 90%, 85% case, usable output is 27.1728 Wh. A 24-hour target limits mean demand to **1.1322 W**. The [old continuous scenarios](../review/RX-energy-baseline.csv) still apply if the network defeats scheduling.

| Condition | Average W | Runtime h | Decision |
|---|---:|---:|---|
| Optimistic minimum | 0.435 | 78.14 | Higher efficiency and fresh cells |
| Typical scheduled | 0.761 | 35.69 | Assumes 18% LTE activity |
| Weak scheduled | 0.983 | 27.65 | Assumes 25% LTE activity |
| Repeated retries | 1.052 | 25.83 | Assumes 20% active, 3 display minutes/h |
| Continuous bright screen and LTE, degraded pack | 4.160 | 5.00 | Misses target |

In the retry case 24.5% active is the approximate maximum at the assumed 0.22 W idle. The firmware dims after inactivity and backs off AT probes. Neither proves modem sleep. Proposed architecture uses a managed separate LTE power domain, queued alerts, bounded reconnect windows, a visible age indicator and manual wake. During any sleep window remote data may be stale. Local protection must work throughout. Worst continuous operation cannot be promised for 24 h. Values outside 0–1 in the duty bound denote a nonbinding limit or an infeasible budget.

The [UPS HAT E](https://docs.waveshare.com/UPS-HAT-E/FAQ) is a candidate. Do not assume the rating of one port applies to another. Require matched cells and protection, verified charger profile, gauge calibration, cold and aged capacity, reverse blocking, cutoff, switchover, recovery, case temperature and antenna coexistence. For the panel alert-only half-hour goal, F2 assumed 1.2/1.95/2.65 W on S1 and 1.4/2.15/2.85 W on T3. Revalidate retained loads independently of RX. No cells, UPS or backup duration are qualified.
