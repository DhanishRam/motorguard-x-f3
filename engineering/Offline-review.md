# F3 • Safety, motor and power review

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The following is the earlier 6.802 assessment. Its case counts remain the comparison baseline.

**Decision — keep all 30 motors inhibited.** The revised panel logic blocks several unsafe sequences in simulation. Two common failures still defeat the candidate external stop architecture. The representative receiver now meets one 24-hour scenario, with little margin. Open the [dashboard](../Dashboard.html) and select **Review** to change the motor, power assumptions or fault combination.

| Area | Before | Now | Evidence gained | Remaining decision |
|---|---:|---:|---|---|
| Functional safety | 4.6 | 5.5 | Reset, replay, feedback and retention corrections | Independent interruption, local isolation and stop-time proof |
| Motor compatibility | 5.3 | 5.9 | 50 point-specific records, OEM cross-checks and range simulations | Exact plates, winding curves, real sensors and site protection |
| Power and thermal | 6.0 | 6.6 | RX policy in compiled code, 24-hour replay and hot-loop limits | Source, transient response, enclosure, battery and charge qualification |
| Firmware | 7.4 | 7.9 | Conservative recovery and fresh feedback tests | Target scheduling, power cuts and fault recovery |
| Simulation and validation | 8.0 | 8.2 | Code and independent models cross-checked | Physical correlation and independent review |

The [weighted estimate](../reports/Score.csv) is **6.802/10**, previously 6.475. Five other categories are unchanged. The score is a judgement of available evidence. It gives no probability of safety. The editable CAD and 66 archived Altium exports are unchanged. The replay reads those files. No new editor run was required for the firmware changes.

## 1 · Functional safety

### Real controller changes

The [before log](../reports/Safety-before.txt) records seven failing synthetic checks per panel. The [current tests](../Lab/firmware/safety_matrix.c) directly exercise the same C decision function used in the diagnostic builds. No synthetic approval enters a field configuration.

- **Reset and restart.** A reset edge at the low tank threshold could coincide with an automatic request. An idle reset now discards a pending automatic cycle and cannot issue a start. Active reset has no stop function. A local stop remains a separate demand.
- **Replay.** The previous last sequence was lost on supply interruption even while RAM and the session survived. Retain the highest sequence within the same epoch, including commands consumed while power is absent. This protects the live state only. Cold boot, malicious epoch replacement and loss of trusted time require external session management. Retained rest and starts history remains incomplete.
- **Feedback.** Reject unqualified run and stop observations, unknown interlocks, malformed history counts and zero rest configuration. A confirmed commanded run that loses measured feedback agreement no longer receives the remaining pickup grace interval. Missing current evidence produces the sensor path. The T3 partial-current fault stays distinguishable and requires a separate channel test and local reset. A stop indication describes the electrical observations only. It cannot establish isolation or standstill.
- **EEPROM.** A damaged newest record previously allowed older totals or a cleared trip to return. A dedicated in-progress marker now distinguishes an interrupted operation from empty storage. Unknown versions, failed reads, dirty records, invalid slot placement and non-contiguous histories reject recovery. This increases lockouts after write interruption. Reserve manual review of preserved raw data. Complete erasure of the latest record, failure before the first write and faults before checkpointing can remain invisible. Independent protection must retain restart inhibition.

[Host builds](../reports/build.txt) cover 4 modes × 8 event types × 4,096 input combinations on each panel, including missing power, invalid signals, stop and epoch changes. These are one-step invariants, supplemented by explicit sequences, 26 write interruption positions and all 192 single-bit changes in the newest 24-byte record. The [ARM replay](../reports/arm.txt) checks the actual diagnostic images under scripted peripherals. The [browser test](../reports/lab-browser.txt) checks that a missing phase is reported accurately. No hardware timing or diagnostic coverage rating follows.

### Independent stop chain

The [model](../tools/system_review.py) separates two proposed series interruption paths, local demand sensing, feedback and an independent current observation. A controller stuck requesting operation cannot veto an independent stop in this model. Each path can weld, retain its drive or miss its own stop input. An alternate supply can bypass both. A common drive fault can hold both closed. Open mirrors plus a measured zero are required for the simulated clear indication. Unknown feedback blocks it. The model assumes an energized path produces observable current and excludes coast, residual pressure, stored energy and motion from other causes.

| Finding | Consequence | Required design evidence |
|---|---|---|
| One path welded, other opens | Energy path interrupted, welded indication prevents clear | Rated diverse removal path and feedback proof before rearm |
| Common drive or alternate supply | Either can maintain energy independently | Site energy inventory, isolation review, segregation and independence analysis |
| Bypass plus falsely zero current | Both mirrors may report open with energy still available | Independent load-side absence and motion verification, with diagnostic failure assessment |
| Missing mirror or current feedback | Clear indication withheld | Defined indication of uncertainty and local inspection before reset |

Across [576 combinations](../reports/Stop-demand.csv) through three faults, 288 retain a path and four give a false clear. These counts include deliberately adverse common failures. They are neither rates nor field observations. The [minimum combinations](../reports/Cut-sets.csv) include two single causes and nine two-cause paths. The false-clear cases share the bypass and false-zero pair. A separate 512-trace reset monitor permits only the clean sequence with reset release, fresh local reset, valid feedback, healthy protection, released demand and a separate new request. This model is a specification for external review. The boards have no independent disconnect or qualified interlock. See [safety allocation](Safety.md) and the [ISO 14118 scope](https://www.iso.org/standard/66460.html).

## 2 · Motor compatibility

The [cross-check](../reports/OEM-crosscheck.csv) adds illustrative hydraulic points for eight identities from the [Kirloskar single-phase chart](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2024/12/KDS-single-phase-pump.pdf#page=3), [three-phase chart](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2024/12/KDS_GMC-Three-Phase-Monobloc-Pump.pdf#page=3) and [KOS chart](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2020/03/KOS.pdf#page=2). Seven agree on model label, HP, phase, voltage and nominal port sizes in the listing reference. Chart model labels lack winding-specific proof. Water power uses 9.80665 × head in metres × litres per second / 1000 in kW. It is a plausibility check only.

**ID 23 needs reconciliation.** The [KDS 550++ listing](https://eshop.kirloskarpumps.com/monobloc-pump-kds-550-5-hp-three-phase-400-volts-size-50-mm-x-40-mm.html) specifies 50 × 40 mm. The newer chart row 35 shows 50 × 50 mm. The [earlier chart](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2020/07/KDS-Three-Phase-Monobloc-Pump.pdf#page=2) shows 50 × 40 mm. Keep the newer hydraulic point excluded. IDs 18 and 19 have different plus suffixes in the single-phase chart. Do not substitute the P versions or the three-phase 325++. ID 26 needs exact variant records. Eighteen missing start ratings, three family proxies and three shaft-power discrepancies remain open. [Motor evidence](Motors.md) details the limits.

### Two-range measurement experiment

The [50 point calculations](../reports/Measurement.csv) cover all 30 IDs. Use catalogue full load or, when absent, 746 W/HP divided by voltage, phase factor and PF and efficiency each between 0.65 and 0.90. Expand current bounds by ±10%. Apply 10× the upper estimated load where starting data are absent. Treat published IA, LRA and family proxies separately. The test start adds 10% to that reference. The wide path rounds up 110% of the test start. The fine path rounds up 125% of expanded high load. These are hypothetical full scales in amperes, never trip settings.

The screen uses a hypothetical isolated 333 mV RMS source at full scale, ±5% output, 0–100 Ω source, the modeled 1.8 kΩ divider and 100 nF filter, 3.15–3.45 V reference and 12-bit conversion. At 25% of low load, require 12 RMS counts on the fine channel, a common interval from 12 wide-channel counts to 90% of fine range and at most 10% simulated error at one count RMS noise. All 50 meet these mathematical criteria with the two separate paths. The fine path must withstand the full start even when its reading clips. The current board has one current input per phase. Separate protected conversion, synchronized sampling, range handover, failed-channel rejection, isolation and saturation behavior need a future implementation.

[Noise replay](../reports/Range-noise.csv) uses 47, 50 and 53 Hz, 16 initial phases and 0/1/3 count Gaussian noise at the low gain corner. Gain is treated as calibrated. The 64-point centered RMS estimator sees worst absolute error of 37.46% on wide-only versus 5.33% on the fine path at one count noise. This excludes transducer nonlinearity and gain drift. [WASM replay](../tools/range_rms.mjs) confirmed all 14,400 quantized frames to the expected fixed-point truncation and rejected 512 rail mutations. No measured motor waveforms were available.

### Evidence intake

Copy [the voltage-specific form](../review/Point-evidence.csv) outside the snapshot. From the project root run `python3 tools/evidence_gate.py path/to/copy.csv` with the documented dependencies. It checks the schema, unique ID, OEM code, phase, board, voltage, frequency and field presence. It rejects malformed numbers, substitutes and attempted releases. A complete submission still needs independent verification of authenticity, ratings, curves, fault coordination and field context. [All 50 rows](../reports/Evidence-gaps.csv) presently lack essential evidence. No approval or controller settings are generated.

## 3 · Power management

### RX policy and endurance

The [receiver logic](../Lab/firmware/reserve.h) now dims to 12 after 15 s under normal or missing gauge conditions, 10 s at ≤20% reported charge and 8 s at ≤8%. Recovery requires three qualifying observations spaced at least 4 s apart, clearing the critical state at ≥13% and low state at ≥25%. Data age ≥12 s is unknown. A new switch edge requests brightness 95. A held key cannot keep the screen bright indefinitely. The alarm input overrides dimming while asserted. This hook is exercised synthetically. The diagnostic target has no qualified live alarm feed. The policy issues no charger commands and leaves motor logic and radio control untouched. Verify sunlight readability and alert comprehension before accepting the idle delays.

[One-second C replay](../reports/Reserve-replay.csv) executes the same policy as the target for up to 24 hours per case. Assumptions include 44.4 Wh nominal, 85% conversion, 80% accessible fraction and 90% retention for the reference battery. The degraded case uses 78%, 75% and 80%. Base loads are 0.22 W logic and 0.09 W allowance, 1.8/0.08 W bright/dim display and 2.0/0.22 W active/idle radio. Simulated gauge feedback uses remaining usable energy, sampled every five seconds. An invalid gauge is modeled separately. Assumed radio activity is 10/30%, 20/50%, 45/90% or 100/100% for regular and reconnect periods. The first ten minutes of each hour use the reconnect fraction. Three, six or twelve switch edges per hour and a ten-second hourly alarm exercise the screen. Pack temperature, self-discharge, regulator dynamics and operator habits are unmeasured.

| Six wakes per hour with ideal gauge | Fixed 30 s | Adaptive | Decision |
|---|---:|---:|---|
| Reference, weak signal | 23.38 h | 24 h with 0.636 Wh left | Small modeled margin |
| Degraded, weak signal | 17.89 h | 18.78 h | Miss |
| Reference, network search | See replay | 17.02 h | Miss |

**38 of 48 adaptive cases miss 24 h.** Do not claim a 24-hour battery life. Values stop at 24 h and are rounded. [Fixed-delay sensitivities](../reports/Duty.csv) use constant display windows and a fixed ten-second alarm, with no hold after the alarm. The C replay extends wake time after the last alarm tick. Its results therefore differ. The next useful inputs are measured radio tail current, startup waveform, actual screen power at both settings and cold, aged usable pack energy. No cell chemistry, charger or pack approval is inferred.

### Thermal and branch limits

The [90-case screen](../reports/Thermal-limits.csv) uses 110 °C as a design target, 3.3 V minus 1.5% as low output, an assumed 100 µA input overhead, and three illustrative thermal paths including the DBV values from the [TI datasheet](https://www.ti.com/lit/ds/symlink/tlv755p.pdf). At 5.25 V input, 0.15 V diode drop and 231.1 K/W, the 20% reserve leaves **93 mA at 60 °C and 65 mA at 75 °C** after rounding down. This supersedes the earlier blanket 100 mA screen for these corners. The overhead and reserve are modeling choices. Require a measured load budget, thermal impedance, effective bypass capacitance, startup and junction margin before relying on a regulator design.

For the [48 feed cases](../reports/Feed.csv), subtract the modeled hot outgoing copper resistance from (source minus 4.75 V minus reserve) divided by peak current. At 4.95 V, 2.1 A and 50 mV reserve, roughly 67 mΩ remains for the entire return, wiring, contacts, protection and upstream resistance. Every 4.75 V source case lacks steady-state headroom. The [repeated burst study](Power.md) still requires separate transient and inrush qualification. No capacitors or supplies were changed. All 28 prior electrical exceptions remain visible.

## 4 · Replay and closure order

Use [validation instructions](Validation.md) to check the archive. The [extension log](../reports/Extensions.txt) and [code](../tools/system_review.py) record the new scenarios. A complete offline replay rebuilds diagnostics and repeats the model and UI tests in a temporary copy.

1. Resolve alternate supplies, independent local interruption, reset priorities and hazard response time with a qualified site design. Reject any design that infers safe isolation from a telemetry packet.
2. Match the motor winding, nominal voltage, starter, fault level, protections, transducers, hot/cold acceleration and reset constraints at each held point. Revisit the KDS discrepancy before using the hydraulic chart.
3. Close fault-limited loop interfaces, thermal and radio source limits, then recalculate endurance with measured input traces and acceptance criteria. Independent review and specific authorization are required before physical work.
