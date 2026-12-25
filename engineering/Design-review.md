# MotorGuard X F3 · Protection, starting evidence and degraded backup

This is the earlier design baseline. See the [subsequent manufacturing study](../manufacturing/README.md) and [GitHub walkthrough](../portfolio/Walkthrough.md).

**Decision** — Keep S1, T3 and RX in diagnostic review. All 30 identities remain disabled. No hardware was modified or operated. The CAD and Altium findings are inherited. [Report path edits](Altium.md) are recorded separately. This review authorizes no fabrication, activation, installation or field work.

[Interactive review](../Dashboard.html) · [Evidence summary](../reports/Design-checks.txt) · [Test ledger](../reports/Tests.csv) · [Qualification gates](../BLOCKERS.md) · [Earlier baseline](Offline-review.md)

| Question | Result | Limit on interpretation |
|---|---|---|
| Can the four earlier false indications recur under the same challenges? | 4 → 0 in the revised observer | A bypass can still energize the load. F3 has no isolation output. |
| What do the 18 missing motor records support? | 18 searches by identity with four query formulations each, 28 voltage points and 4,032 controller challenges | No new verified starting amperes |
| Can RX cover 24 h on degraded power? | 108 Wh covers the modeled weak-signal case. The stationary 360 Wh option covers even the sustained alarm stress. | Energy available and loads are assumptions. Transfer, charge and peak-current performance remain open. |

## 1 · Distinguish idle from isolation

The [old truth table](../reports/Stop-demand.csv) used open mirrors and an apparent zero current. Every old false indication included a bypass and an undetected false zero. The other three rows added one false-open mirror or a stuck controller request. A bypass can supply a stationary, unloaded terminal. A current reading cannot exclude that condition.

### Implemented behavior

- The C panel core explicitly names the observation **electricalIdle**. The lab reports unverified isolation in English and Hindi. The idle bit is used for simulated delivery accounting. It never establishes safe access.
- The [panel logic](../Lab/firmware/core.c) withholds idle and confirmation on a latched interlock. The [lab](../Lab/README.md) adds simulated downstream voltage and loss of proof. Each blocks local start, in-fault reset, permit and idle on both panel variants. Normal feedback alone leaves the interlock latched. Reset cannot start the pump. These are fixture inputs. No downstream sensor is fitted.
- The [device task](../Lab/firmware/panel_task.h) additionally forces a failed chain for any installation mode beyond monitor. The site loader already restricts hardware to monitoring. The diagnostic target retains its final request and permit fault check, and no actuator backend. The browser lab is a separate synthetic full-control fixture.

### Candidate independent observer

The [C observer](../Lab/firmware/stop_observer.h) consumes observations only. A separate [plant generator](../tools/stop_review.py) retains the hidden energy path and maps faults to observed validity and value masks. Bits from least to most significant represent two open contact indications, zero current, two independent downstream absence-of-voltage indications, standstill, released pressure and local isolation position. A missing channel cannot be treated as affirmatively clear. The proposed observation points must cover all accessible conductors and alternate feeds. Coasting and trapped pressure can persist independently.

The test contract uses synchronous samples younger than 50 ms, maximum 100 ms between scans, consecutive counters, a stable nonzero epoch and a 500 ms dwell before a release, local acknowledgement and release. A request, lost demand, failed health, invalid sample, duplicate sequence or discontinuity withdraws the result. The caller must invalidate the indication when scans stop. Independent timeout hardware and the physical response budget are unresolved. The constants are test stimuli without a safety rating. The observer produces a diagnostic result only. It has no connection to actuation, controller reset, or service access.

| Challenge | Cases | Live paths | Positive synthetic results | False indications | F3 clear |
|---|---:|---:|---:|---:|---:|
| [Original set, revised observer](../reports/Stop-comparison.csv) | 576 | 288 | 32 | 0 | 0 |
| [26 independent fault flags, up to three at a time](../reports/Stop-expanded.csv) | 2,952 | 816 | 84 | 0 | 0 |
| [Adversarial controls](../reports/Stop-residual.csv) | 3 | 3 | 3 | 3 | 0 |

The expanded set includes the original challenges. Only the original comparison columns use the old indication logic. No fault frequency or probability is inferred. The [compiled tests](../Lab/firmware/proof_test.c) sweep 65,536 validity and value pairs, 512 timed disturbances, counter wrap and held acknowledgements. Positive synthetic results show that qualifying observations are reachable. The separate F3 bound with missing independent channels intentionally never indicates isolation.

**Residual risk.** A common blind connection can fool both voltage monitors while a bypass exists and the current sensor reads zero or the circuit is unloaded. Two simultaneous false-low voltage channels can do the same with a lying current sensor. Qualification needs an independent energy-source inventory, isolation of every supply, separation of sensors and test points, monitored interruption, stored-energy controls and a verified local procedure. No software indication substitutes for these. The [ISO 14118 scope](https://www.iso.org/standard/66460.html) informs the restart analysis. [OSHA 1910.147(d)(5–6)](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147) is a reference for stored energy and verification, without a claim of Indian legal applicability or conformity.

## 2 · Starting-current investigation

The [source log](../review/Start-investigation.csv) gives the queries, primary references, archived source digests and identity caveats. Search leads can point to adjacent variants and are for discovery only. The [source register](../reports/Sources.csv) binds archived OEM pages to hashes. OEM material and government-domain searches did not establish a matching winding, phase, voltage, frequency and start method with traceable current. This finding covers material reviewed here. It says nothing about private test records.

- **Shakti IDs 1–7.** The [MCIP tables](https://shaktipumps.com/wp-content/uploads/2025/09/4-Inch-MCIP-Catalog_L9_Dt-28-May-2025.pdf#page=6) support full-load data. Starting capacitance is in µF. The [QF manual](https://shaktipumps.com/wp-content/uploads/2025/09/Submersible-Pump-QF-Installation-Manual__L18_Dt-06-Sep-2025.pdf) gives a family ratio of 4–6 times full load. [Start status](../reports/Start-status.csv) computes this sensitivity separately for 17 voltage points. It supplies no SKU-specific rating or protective limit. Keep 9000024978 distinct from 9000024908, verify the dual power description of 9000013804 and retain the three [shaft-power discrepancies](../Shakti-reconciliation.csv).
- **Kirloskar IDs 17–27.** All eleven SKU strings match the archived OEM HTML metadata. No corresponding starting current was found. Separate the [230 V single-phase KDS-325++](https://eshop.kirloskarpumps.com/monobloc-pump-kds-325-3-hp-single-phase-230-volts-size-65mm-x-50mm.html) from the [415 V three-phase version](https://eshop.kirloskarpumps.com/monobloc-pump-kds-325-3-hp-three-phase-415-volts-size-65-mm-x-50-mm.html). The [KDS chart](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2024/12/KDS_GMC-Three-Phase-Monobloc-Pump.pdf#page=3) still conflicts with the delivery port for ID 23. No Shakti ratio was carried into a Kirloskar row.
- The remaining nine catalogue start references and three Waterman family proxies retain their [existing limits](Motors.md). Every point still requires traceable hot and cold acceleration, starter, duty, sensor range, independent protection and reset evidence. The [intake form](../review/Point-evidence.csv) cannot release a profile.

The [host challenge](../Lab/firmware/start_test.c) drives the production-source decision function in a synthetic fixture. For each missing point an illustrative upper run estimate sets the scale. The experiment uses square RMS envelopes at 1, 4, 6, 9, 10 and 12 times that scale for 200, 980, 1,000 or 1,600 ms. Fault choices include normal, invalid or stale frame, voltage sag, stop and current loss. Time crosses the 32-bit wrap. A separate [Python check](../tools/start_review.py) compares the first request drop and cause against the test oracle. The artificial 10× stall boundary drops at the first 20 ms observation. Sustained 4–9× trips at the artificial 1 s boundary. An earlier trip can preempt the scheduled disturbance. A drop of −1 denotes no drop during the synthetic interval. These [4,032 cases](../reports/Start-challenges.csv) exercise branching and timing. They do not predict actual acceleration, heating, CT saturation or protection selectivity. No threshold is exported.

## 3 · 24-hour backup under degradation

**Recommended study variants.** Keep the 44.4 Wh pack as a constrained experiment. Use the 108 Wh external option as the portable weak-signal design candidate. Reserve the larger 360 Wh option for a stationary receiver that must tolerate sustained alarms and continuous radio demand. Both alternatives are separate external power-path proposals. Their mass, installed cost and qualification are outside the present PCB BOM.

The RX [refresh policy](../Lab/firmware/rx_budget.h) defers the next routine diagnostic refresh from 10 to 100 seconds after successful registration while quiet. A switch or alert removes the extra delay. Status becomes unconfirmed after 10 seconds without a fresh result and during the next probe cycle. Serial processing, normal timeout and registration-failure backoff continue. This changes local polling. It cannot control network search, paging, retries or radio tail power. No alarm, STOP or priority message should be delayed to satisfy this budget.

The [one-second C replay](../Lab/firmware/endurance.c) runs the adaptive display policy over a full day. The [independent sum](../tools/endurance.py) integrates on-time by component. Each pack has 75% accessible energy, 80% retention, 78% conversion and a separate 60 mW input-side allowance. Start full within that usable range. Output load includes 0.22 W logic, 0.09 W allowance, display 0.08/1.8 W and radio 0.22/2 W. In sustained alarm the allowance rises to 0.14 W with display and radio continuously active. The high-load screen multiplies the entire output demand by 1.2. No incoming charge is credited.

Regular trials use 3, 6 or 12 wakes per hour, hourly ten-second alarm, ideal or missing gauge and scheduled, weak, search or continuous radio demand. Regular/retry active percentages are 10/30, 20/50, 45/90 or 100/100. The first ten minutes of every hour use retry duty. All key and alarm ticks force active demand. Batch is an optimistic counterfactual where nonurgent work fits the first four seconds per 100. Tail10 adds ten seconds after each event. Forced keeps the radio active. A network requiring continuous service belongs in the forced or unrestricted study. After depletion the integral continues to measure deficit. Empty_h of zero means no depletion by 24 hours.

| Case | 24-hour result | Interpretation |
|---|---|---|
| 44.4 Wh, weak, six wakes, ideal gauge, unrestricted | Empty at 17.95 h | More conservative than the old 18.78 h because of overhead and priority ticks |
| 44.4 Wh, same case with batching | 9.3% usable reserve | All 24 regular baseline batch cases pass. All 24 fail with the extra ten-second tail or 20% more load. |
| 108 Wh, weak, six wakes, ideal, unrestricted | 44.9% usable reserve | No batching credit required |
| 108 Wh, search, twelve wakes, missing gauge, unrestricted, +20% | 3.94% usable reserve | Too little margin for a general claim. Continuous operation misses. |
| 360 Wh, sustained alarm, +20% | 60.96 Wh input reserve, 28.22% usable | All 240 cases for this stationary option pass the energy screen |

Usable input Wh equals nominal Wh × 0.75 × 0.80. Required input Wh equals output Wh / 0.78 + 1.44. The last case draws 4.992 W output for 24 h, requiring 155.04 Wh input from 216 Wh usable. That requires 258.4 Wh nominal with no reserve or 344.54 Wh rounded up for a 25% usable reserve. Check the [720 traces](../reports/Endurance.csv) and [grouped results](../reports/Endurance-summary.csv). These counts include deliberately overlapping schedules and equivalent worst cases.

### External supply design boundaries

The [candidate parts and qualification list](../review/Backup-candidates.csv) uses nameplate arithmetic for protected [12 V 9 Ah](https://www.bioennopower.com/products/12v-9ah-lifepo4-battery-pvc) and [12 V 30 Ah](https://www.bioennopower.com/products/12v-30ah-lfp-battery-pvc-blf-1230as) packs. Available Wh must be verified for age, temperature, load and cutoff. Use independent manufacturer-compatible charge management. Charging while supplying the receiver has no approval. Do not connect a 12 V source to a 5 V rail, existing battery interface or J5 monitor. Do not parallel sources.

Conceptually, protected DC inputs feed a supervised priority power path, a held-up intermediate bus and regulated 5 V distribution. Independently limited branches serve logic/display and LTE. Branch faults must preserve the alarm path. The [TPS2121](https://www.ti.com/product/TPS2121) and [TPSM63606](https://www.ti.com/product/TPSM63606) are evaluation candidates only. A common converter can fail both branches. Separate conversion or independent alarm reserve needs assessment. Verify priority thresholds across the entire source range, reverse isolation, source and fuse ratings, current limit, slow-start, fault recovery, quiescent load, efficiency and thermal performance before selection. No conversion or switch ratings are inferred from a pass.

- **Transfer.** [480 idealized corners](../reports/Transfer.csv) use 10/12/14.6 V pre-transfer, 47–470 µF effective, 25/75 mΩ ESR, 5–1,000 µs interruption, 2.1/2.5 A LTE plus 0.65 A AUX, 5.25 V upper rail and 70/78% efficiency. The 8 V floor is an assumed system guard. Bound the initial ESR drop with maximum constant-power current at that floor, then integrate capacitor energy. [Numerical integration](../tools/transfer.py) cross-checks the analytical floor crossing. The 220 µF case gives at least 147 µs under these assumptions. A proposed 100 µs maximum interruption needs actual evidence. Even 470 µF misses the longest interruptions. Include wiring, startup inrush, ESR/ESL, brownout and switch recovery in qualification.
- **Regulation.** [324 sensitivities](../reports/Regulation.csv) shift the linear [repeated-burst study](Power.md) by source tolerance. At 470 µF effective the ±1% and ±2% screens pass all 27 branches each. The ±4% screen passes none. Exclude the [4%-accuracy comparison module](https://www.pololu.com/product/2851) from this assumed branch. Target ±1% combined regulation before branch losses. Confirm ripple, tolerances, peak output, load-step response and stability with the selected converter and effective capacitance. No capacitor change to F3 is implied.

## 4 · Scoring and audit

The [engineering score](../reports/Score.csv) retains all ten weights. From 6.802, the increments are safety 0.105, power 0.050, firmware 0.012, simulation 0.036, motor compatibility 0.016 and documentation 0.012, totaling **7.033/10**. Safety credit covers explicit observation requirements and executable fault rejection. Power credit covers the scheduling change and quantified architecture. No credit is assigned for new OEM current values, fitted protection, physical battery life, PCB changes, cost savings or independent validation. The original 28 electrical screening exceptions remain open.

The earlier portfolio judgement was 8.4 without itemized weights. The [new portfolio rubric](../reports/Portfolio.csv) weights replay 30%, traceability 25%, clarity 20%, disclosure 15% and handoff 10%, giving **8.67/10**. This is a fresh reasoned assessment. The two portfolio scores lack a common historical breakdown. Commercial readiness remains **1.5/10**. These are author estimates, subject to reviewer judgement.

Use [validation instructions](Validation.md) to reproduce the checks. The offline replay verifies source references and hashes in the register. It does not repeat live web searches. The three score thresholds have no role in any controller or power decision.
