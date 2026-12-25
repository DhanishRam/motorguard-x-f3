# MotorGuard X F3 • engineering handoff

**Historical handoff · 25 December 2026 · HOLD all 30 motors**

This records the earlier private review. See the [current public portfolio](README.md), [Altium gallery](portfolio/Gallery.md) and [app integration](engineering/Telemetry.md) for subsequent work.

All three [Altium jobs](engineering/Altium.md) compiled cleanly with zero DRC warnings or violations. The 911 pin assignments and all active nets agree across the native and plotted evidence. ECO review and manufacturing qualification remain open. **Do not fabricate, flash, install or operate from this package.** No independent starter design or physical protection evidence exists.

Open [the dashboard](Dashboard.html), [the project index](README.md), [Altium workspace](CAD/MotorGuard-X-F3.DsnWrk), [test ledger](reports/Tests.csv) or [release gates](BLOCKERS.md). The archive is a private repository snapshot. F1, F2 and the supplied ZIP were retained. No purchase, supplier contact, publication, deployment or physical test occurred.

## GitHub snapshot

The [PCB walkthrough](portfolio/Walkthrough.md) and [manufacturing review](manufacturing/README.md) extend the earlier design assessment below. The original Altium project inputs match the reviewed files. Workstation paths were removed from [22 review files](reports/Path-edits.csv). No new native editor run, fabrication or hardware test occurred. The manufacturing scenarios and process controls are proposed studies only.

## Earlier design review scores

| Measure | Rating | Basis |
|---|---:|---|
| Pre-prototype engineering maturity | **7.03/10** | 7.033 weighted, following 6.802 in the first offline review, 6.475 at the Altium review and 6.216 at the original F3 review. F2 was 5.757 under the same assessment. |
| Private GitHub portfolio quality | **8.67/10** | [Portfolio rubric](reports/Portfolio.csv) covers reproducibility, evidence navigation, traceability, disclosure and handoff. Unconfirmed assembly datums, incomplete part identification and evidence signoff limit the rating. |
| Commercial production readiness | **1.5/10** | No qualified prototype, approvals, controlled manufacturing process or validated installation. |

F2's original 7/10 had no category breakdown. [Previous and current scores](reports/Score.csv) are reviewer estimates, including the work required for 9/10. They measure engineering evidence, not field reliability. Documentation improved but cannot offset an unproven protective chain.

## Current engineering decision

Read [the design record](engineering/Design-review.md) for the current evidence. The assessment increases 0.231 under the original engineering weights. The portfolio estimate now has a separate rubric. Neither is an external assessment.

- The revised observer rejects the four original false indications. All 288 original live paths remain in the fault challenge. Shared failures can defeat the proposed instrumentation. F3 supplies no isolation verdict.
- Eighteen identities still lack exact starting current. The research log maps 28 affected operating points to source records and 4,032 synthetic controller challenges.
- The 108 Wh external option meets the modeled degraded 24-hour weak-signal target with margin. The 360 Wh stationary option covers all 240 of its modeled cases. The 44.4 Wh study depends on a tight radio budget. No hardware autonomy is established.

## Earlier Altium review

The weighted increase of 0.259 comes from the compiled circuit audit (+0.024), plotted layout and gap checks (+0.084), power sweep (+0.020), watchdog fix (+0.024), broader validation (+0.072) and placement, aperture and continuity evidence (+0.035). These are reviewer estimates under the existing rubric. No credit was added to motor compatibility, safety, cost or documentation.

A 180 ms pause exposed a missed deadline on both panel builds. Previously each resumed four watchdog edges in the next 650 ms. The patched builds resumed sampling and decisions with zero further edges in that interval. See [firmware](engineering/Firmware.md). The [repeated power sweep](reports/Burst-grid.csv) also identifies a candidate external feed using at least 220 µF effective in the tested grid. No part was substituted.

The current targets are at least 8.5 in portfolio quality and 7.0 in engineering. An engineering score of 8.5 would still require stronger evidence for independent protection, motor compatibility, power integrity and component qualification.

## F2 → F3 change record

| Area | Verified F2 evidence | F3 outcome |
|---|---|---|
| Native CAD | 295 placements, 911 pins, 171 active board nets. Archived Altium outputs checked. | All assignments and 90 NC positions retained. Six 2.7 kΩ pull-ups and 192 further width changes. No rules altered. Clean ERC and DRC. MD1 header centroid differs from body origin by 3.84 mm. |
| Access | 77 combinations without dedicated pad or connector | 64 provisional probe candidates. 13 need pre-fit access or new test lands. |
| Electrical | 31 of 69 screens exceeded targets | 28 remaining on comparable grid. Added five ngspice transients, 50,000 draws and thermal, noise and frequency studies. Four transient cases below assumed floor. |
| Backup | 28.66 / 15.28 / 10.52 h reference scenarios | Screen dim and probe backoff implemented. Retry budget 25.83 h only at assumed 20% radio activity. Worst continuous estimate 5.00 h. |
| Firmware | Two-page journal and unconditional loop pulse | Version 2 rotates across 32 pages, excludes old data from writes and requires separate migration. Capture timestamps, progress gating and capped retries added. Target DMA and secure deployment remain open. |
| Validation | 166 selected broken endpoint cases, 594 rule assertions, 7,424 legacy frames | 169 selected F3 breaks, same rule and frame checks, 21 sanitized host builds, 6 ARM scenarios, 38.88 million inhibited controller cycles, 64-panel loopback TLS and 7-language browser preview |
| Motors | 18 absent starts, 3 Shakti discrepancies, 3 Waterman family proxies | Source checks confirm holds. IDs 19, 20, 24 and 25 have theoretical off-grid CT windows with poor low-load resolution. None survives 10% opposing shifts. |
| Installed cost | S1 + RX ₹83,657.22 and T3 + RX ₹89,017.22 | Retained ₹83,664.72 and ₹89,024.72. Conditional ₹66,918.76 and ₹72,278.76. No firm quotations. |

## Highest-priority decisions

1. Resolve independent interruption, overload, leakage, phase, local reset, restart and welded-contact protection for the actual panel before any operational release. See [safety allocation](engineering/Safety.md).
2. Obtain motor and transducer evidence, fault-limited loop interfaces, backup source impedance and aged-pack data. Address the 28 exceptions by circuit and qualification evidence. See [power](engineering/Power.md) and [motors](engineering/Motors.md).
3. Reconcile package drawings and field connector ratings. Recheck display availability and UART limits. Validate exact variants and assembly access. Resolve the three MD1 references, tight panel gap, drill-sized flashes and ECO review. See [hardware](engineering/Hardware.md).
4. Qualify firmware deadlines, power-loss migration, recovery, identity, RF and true data delivery. The host models do not confer control authority. Test local comprehension for every [farmer issue](reports/Traceability.csv) and [option](reports/Options.csv).
5. Reprice the retained and alternative designs with matched GST, freight, installation and warranty. [Economics](engineering/Cost.md) describes the conditional discounts. No savings are approved.

## Reproduce

Verify the detached archive hash first. From the extracted MotorGuard-X-F3 folder run `python3 verify.py` and, with the [documented dependencies](engineering/Validation.md), `python3 verify.py --full`. The second command rebuilds diagnostics, reruns checks in a temporary copy and compares deterministic files. Physical work and live Altium execution are excluded. Keep the original manifest and review any changes as a new revision.
