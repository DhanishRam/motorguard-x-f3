# Requirements and validation ledger

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The new review supersedes earlier estimates where marked.

[Results index](../reports/Tests.csv) • [FMEA](../reports/Risks.csv) • [Qualification gates](../BLOCKERS.md)

| ID | Requirement and acceptance | Evidence | Disposition |
|---|---|---|---|
| HW1 | All assigned schematic pins reach exactly one PCB copper group with no new pin assignments. Digital gap ≥0.175 mm. | [Native](../reports/native.txt), [delta](../reports/delta.txt) | [Three native jobs passed](Altium.md). ECO review open |
| HW2 | Every net has a qualified measurement path. Manufacturer drawings, assembly and RF verified. | [Fixture](../reports/Fixture.csv), [footprints](../reports/Footprints.csv), STEP reports | Open |
| P1 | Remain within recommended part limits, target Tj ≤110 °C and maintain candidate CELL5 floor 4.75 V. | [SPICE](../reports/Spice.csv), [thermal](../reports/Thermal.csv) | Exceptions remain |
| P2 | RX lasts ≥24 h at agreed weak-signal duty, temperature and aged capacity. | [Budget](../reports/Power.csv) | Calculated only |
| SF | Independent protection, no false stop confirmation, local reset and no unintended restart under any single assessed fault. | [Safety review](Safety.md) | External design required |
| FW1 | No hardware actuation or profile activation and no stale frame accepted as fresh. | [Emulation](../reports/arm.txt), [soak](../reports/extra.txt), source | Output inhibition tested. Sensor integrity open |
| FW2 | Reject malformed configuration and recover the newest unambiguous intact journal or remain inhibited. | [Host tests](../reports/build.txt) | Model pass. Migration and physical power cuts open |
| FW3 | Reject replay, mismatched authorization, invalid signatures and stale telemetry. | [Service](../reports/service.txt), [offline envelopes](../reports/extra.txt) | Host only |
| M1 | All 30 identities require documented overload, rest, calibration and start clearance. | [Per-motor decisions](../reports/Motors.csv) | 0 released |
| UX1 | Every issue has threshold, failure handling and closure evidence. Full local comprehension and alarm access required. | [Rule matrix](../reports/Traceability.csv), [browser tests](../reports/ui.txt) | 54 modeled, no field outcomes verified |
| C1 | Reduce total installed costs 20–30% without removing protection. | [INR cases](../reports/Costs.csv) | No quoted saving |

The [expanded review](Offline-review.md) adds the panel input matrix, stop-demand counterexamples, motor evidence intake and timed RX replay. The default verification checks archived bytes, inventory and counts. The full verification also reruns the test programs and compares deterministic registers and dashboard files.

## What the checks establish

The F2 replay used archived outputs. F3 subsequently ran all three local Altium Checks jobs and replayed the resulting plots and netlists. The [CAM inventory](../reports/Altium-files.csv) binds the native inputs to these exports. The first loopback attempt was sandbox-blocked. Separate [service retry](../history/baseline/service.txt) and [ARM replay](../history/baseline/arm.txt) passed. F2's historical sanitizer log was not independently regenerated against the original release. F3 built 21 address/undefined-behavior sanitized host targets plus separate DMA and controller tests. Static analysis covered the host compilation units. The emulator uses scripted register responses and manual IRQ dispatch, 24,000 instructions for the main foreground slices after an initial T3 timing mismatch at lower emulator allowance. That allowance is not a silicon timing measurement. A 36-hour simulated hold run per identity injects requests, state resets, supply and stop changes and timer rollover. It does not demonstrate successful controlled operation.

The 7,424 legacy waveform frames, the additional CT grid, the 11,520 synthetic noise frames and the host fitting experiment answer different questions. Do not add them into a pass rate. Similarly the 594 farmer checks cover 11 boundary/invalid conditions per rule. They do not measure the quality of the trigger, calibration or advice.

## GitHub snapshot checks

The [production study](../manufacturing/README.md) adds process sensitivity, part mapping, placement mutation, inspection record and fixture checks. The [workspace guide](../CONTRIBUTING.md) lists the lightweight offline tests. The repository edition uses the repository fingerprint for redacted exports and retains each original native run hash. All design inputs must still match the Altium run.

## Reproduction

From a clean extraction run `python3 verify.py` with Python 3.13 for the exact manifest, counts and release checks. Run `python3 verify.py --full` with the pinned dependencies, Node 24, Clang with sanitizer support, local Chrome and ngspice shared library. The full command uses a temporary copy, ephemeral test certificates, loopback sockets and an isolated browser profile. It executes only local diagnostics. On macOS select the KiCad shared library or set NGSPICE_LIB. The ARM emulator needs JIT permission. Do not run Python with optimization. Timings and binary debug metadata can vary by platform.

Optional parent comparison is `python3 tools/delta.py /path/to/extracted-F2` in a disposable working copy. To recreate the native directory without overwriting anything, run `python3 tools/revise.py /path/to/extracted-F2 /new/empty-destination-name` where the destination does not exist. Follow with the independent audits in [Hardware](Hardware.md). To regenerate native evidence use the Windows editor and follow [the recheck instructions](Altium.md). The stored parent evidence in history and review is dated context. F3 reports take precedence.
