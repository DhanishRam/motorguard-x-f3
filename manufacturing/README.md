# Manufacturing review · HOLD

This directory is a design study for three boards. It provides proposed inspection records and rejection criteria. There is no approved machine file, assembly drawing, pilot lot, calibrated fixture, yield result or field release.

[Controls and owners](Control-plan.csv) · [Open issues](../BLOCKERS.md) · [Source geometry](../engineering/Hardware.md) · [Test index](../reports/Tests.csv)

## Assembly reconciliation

The [routing register](Routing.csv) reconciles all 295 BOM positions with exported placements, native-derived pad geometry, cost lines and top paste apertures. The review separates 230 surface-mount positions, 45 interface positions, 11 other through-hole positions and nine unpopulated test pads. Interface positions include wiring and the display connection. Do not assume a header is fitted to a bare pad. The external UPS is a separate cost line.

Every reference was challenged with a wrong orientation, a 0.05 mm export translation, a changed package and a changed value. The [checker](../tools/production.py) rejects all 1,180 isolated mutations. This tests disagreement among files. A systemic error common to every file could survive. The comparison tolerance is a numerical identity check, independent of actual assembly capability.

**MD1 remains on hold on all boards.** Header centroid y is 3.84 mm below body origin. A matching discrepancy is expected in the frozen export. Confirm the physical carrier, origin, pin one, placement convention and tooling before changing a machine file. The [placement ledger](../reports/Placement.csv) retains both datums.

### Procurement

The [candidate list](Source-candidates.csv) maps 137 generic passive positions to four additional part numbers for review. It preserves every original cost assumption. The checks cover nominal value and footprint family. They exclude 0.1% networks, thermistors and other special cases. Compare each part against its drawing, operating stress, temperature coefficient, lead time, lifecycle and authorized source. No item has purchasing approval.

- [TDK C2012X7R1H104K125AE](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C2012X7R1H104K125AE) is a 100 nF X7R candidate. Confirm mounted height, effective capacitance, DC bias and availability for each circuit.
- Panasonic [10 kΩ](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ6ENF1002V), [1 kΩ](https://na.industrial.panasonic.com/products/resistors/smd-chip-resistors/series/57494/model/67525) and [330 Ω](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ6ENF3300V) candidates require individual pulse, derating and voltage checks.

## Process windows

| Study | Computed result | Decision |
|---|---|---|
| [Stencil](Stencil.csv) | 668 rectangular apertures × 4 foil thicknesses × 2 insets. 40 VSSOP lands fall below 0.66 at 180 µm with 25 µm inset per edge. | Exclude this corner from the proposed process. Compare 125 and 150 µm with paste inspection before any selection. |
| [Plated holes](Ring.csv) | 655 modeled plated features × 3 offsets. At 100 µm offset and assumed 25 µm radial growth all 421 vias have 50 µm residual. | Below the project screening target of 75 µm. Require actual registration, finished-hole and etch tolerances. |
| [Single-contact loss](Contact-loss.csv) | Every one of 821 connected contacts breaks at least one of 650 planned comparisons when individually disconnected. | Abstract graph only. Excludes 90 unused contacts, latent leakage, redundant copper paths and inaccessible metal. |
| [Separation](Separation.csv) | 5,311 unordered pairs across the three active net sets | Plan only. No electrical stimulus, leakage test, threshold or fixture is approved. |
| [Yield scenarios](Yield.csv) | 336 conditional costs using the retained BOM and 7 installed scopes | No quote or measured process yield. Reprice external backup separately. |

For rectangular apertures use area divided by wall area, **LW / [2t(L+W)]**. The 0.66 reference is a screening choice informed by [TI SPRAAV2A, stencil discussion](https://www.ti.com/lit/an/spraav2a/spraav2a.pdf#page=7). Its package context differs from F3. On U5 a 1.44 × 0.285 mm opening reduced by 25 µm per edge becomes 1.39 × 0.235 mm. Ratio is 0.55838 at 180 µm, 0.67005 at 150 µm and 0.80406 at 125 µm. The corresponding ideal volumes are 58.797, 48.998 and 40.831 nL. Volume here assumes complete fill and transfer. Paste, stencil wall finish and solder-joint requirements remain open.

For drilled features use half the difference between minimum land width and modeled hole diameter, less lateral offset and assumed radial growth. The full native audit additionally checks every via against 0.65 mm land and 0.30 mm drill. The 12 nonplated holes remain separate. Registration of 75 µm leaves exactly the target ring on these vias before any etch loss.

## Probe access

![RX pair spacing](../portfolio/fixture.svg)

The [initial spacing study](Spacing.csv) compares nearest neighbours among 64 previously identified top-side candidates within each board. The two RX conflict rows describe one pair. For RX, [staggered coordinates](RX-staggered.csv) improve the minimum from 2.440 to 2.61266 mm for all 91 combinations of 14 contacts. Nine coordinates change. Copper remains unchanged. Minimum modeled free radius is 0.27 mm, leaving 70 µm radial allowance with a 0.40 mm tip. Relative pitch margin is 72.66 µm. Independent 40 µm position errors directed toward each other could exhaust it.

The 2.54 mm pitch and tip diameter are study assumptions. The model excludes solder fillets, spring angle, travel, mask shift, registration, force, wire access and contact reliability. All 13 previously unresolved locations remain open across the three boards. The fixture model covers a subset of all nets. See [original access list](../reports/Fixture.csv).

## Economics and traceability

The illustrative set cost is installed baseline + assembled subtotal × (1/yield − 1) + setup / good sets. Recoverable rework, logistics, taxes, warranty and certification need separate treatment. For 100 complete three-board sets, 95% assumed assembly yield and ₹50,000 setup increase the modeled cost per good set from ₹144,515.79 to ₹147,558.78. The stationary pack is outside this estimate.

The [blank traveler](Traveler.csv) records identifiers and evidence references. Keep real records outside this repository. The [validator](../tools/traveler.py) checks one lot at a time, binding each serial to board type, frozen PCB, diagnostic image fingerprint, calibration date and inspection ID. It expects seven distinct text records beneath the serial directory. Each first line has the form `Lot|Serial|Board|Phase|Inspection` followed by a nonempty body. See the validator for the exact phase names. A hardware record would require a separately authorized build and new reference hashes. The current image identity is solely for the offline exercise.

Run from the project root.

```sh
python3 -B tools/production.py --check
python3 -B tools/traveler.py --test
```

The test uses temporary synthetic records. It rejects 79 invalid submissions including substituted builds, duplicated serials, expired calibration, missing or reused records, open nonconformance and attempted release. Even a structurally complete sample stays on hold. Authenticity, accuracy and signoff require separate review.
