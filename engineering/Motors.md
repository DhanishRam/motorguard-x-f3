# Compatibility • 30 held identities

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The new review supersedes earlier estimates where marked.

[Latest firmware, evidence and operating limits](Offline-review.md)

[Motor decisions](../reports/Motors.csv) pair identity, electrical values and unresolved fields with [50 individual operating points](../Rating-check.csv), [interface review](../Profile-review.csv), [limits](../Input-sweep.csv) and [blank field records](../review/Field-evidence.csv). Question marks are unknown. Ratings are catalogue or inherited screening data. No test plate, motor start trace, winding-specific restart agreement, CT saturation curve or verified starter is available. The 10 single- and 20 three-phase identities remain disabled.

## Independent catalogue check, 25 December 2026

[Acquisition records](../reports/Sources.csv) include hashes of the nine technical PDFs and twelve HTML pages. The manufacturer files remain external. The check used rendered pages where PDF text was unavailable. The inherited [query register](../review/Start-search.csv) retains its original dates.

* IDs 1–7. [Shakti MCIP, PDF pages 6–7](https://shaktipumps.com/wp-content/uploads/2025/09/4-Inch-MCIP-Catalog_L9_Dt-28-May-2025.pdf#page=7) gives FLA and performance, plus capacitor information for 1 and 3. The starting column on the single-phase table is capacitance, not starting amperes. No model start current was recovered. Keep 9000024978 distinct from 9000024908.
* IDs 2, 5, 7. Recomputed shaft kW as √3 × line volts × line amperes × PF × efficiency / 1000. The 415 V entries yield 1.594 vs 1.5, 3.177 vs 3 and 5.805 vs 5.5 kW. The [rounding check](../Shakti-reconciliation.csv) leaves excess even at the low rounding bound. The [earlier edition](https://shaktipumps.com/wp-content/uploads/2025/04/4_MCIP_MOTOR_PRODUCT_CATALOGUE.pdf#page=7) is additional context. This warrants same-load clarification, not a declaration that the motor is defective. Never substitute calculated current.
* IDs 8–14. The [4-inch premium catalogue](https://shaktipumps.com/wp-content/uploads/2025/04/4Inch_Premium_Motor_Catalog_L10_23Dec2023.pdf) separates 50 and 60 Hz data. Keep 50 Hz LRA as a screening point. IDs 15–16 use the [6-inch NG table, PDF page 8](https://shaktipumps.com/wp-content/uploads/2025/04/6_Inch_Premium_NG_Motor-Product_Catalog_17Jun22.pdf#page=8), whose 415 V 5.5 and 7.5 kW rows show IN/IA of 12.5/56 and 16.2/73 A. Verify code-to-winding correspondence. IA alone supplies no time-to-speed, breaker or thermal limit.
* IDs 17–27. All eleven [official product pages](../Online-evidence.csv) were retrieved and the model/phase/HP/voltage titles checked. The only matching “current” text in each extracted body referred to shopping items. No usable FLA, inrush or start duration found in that text. Embedded images and unpublished records remain open. The [230 V single-phase](https://eshop.kirloskarpumps.com/monobloc-pump-kds-325-3-hp-single-phase-230-volts-size-65mm-x-50mm.html) and 415 V three-phase KDS-325++ are different identities. Use URLs in the register and actual product descriptions, never HTML title alone or a neighboring suffix.
* IDs 28–30. The [Waterman SS list](https://www.watermanpump.com/4-single-piece-ss-design-motor.php) ties W4TP0030H5SS, W4TP0050H5SS and W4TP0075H5SS to 2.2, 3.7 and 5.5 kW. The [family table, PDF page 32](https://www.watermanpump.com/pdf/export-submersible-motor.pdf#page=32) gives 6.30/30.80, 10.20/35.20 and 14.10/54.80 A for matching powers at 415 V, 50 Hz. It lacks the specific codes on those rows. Retain family-only status and request a winding sheet before deriving thresholds.

## CT selection is a measurement problem

The [792-pair grid](../review/CT-trials.csv) admits 385 cases to waveform simulation. The [new continuous-range screen](../reports/CT-window.csv) uses only the hypothetical 746 W/HP, PF and efficiency between 0.65 and 0.90, a 10× maximum start and 10% headroom. FS must exceed 11 × the highest inferred full-load current and be at most 25 × the lowest inferred full-load current so quarter load is ≥1% FS.

| ID | Mathematical FS window A | Example FS for sensitivity A | FS window with opposing ±10% shifts |
|---|---:|---:|---|
| 19 | 253.34–300.32 | 277 | Empty |
| 20 | 81.06–96.10 | 89 | Empty |
| 24, 25 | 210.25–249.25 | 230 | Empty |

A nominal fit yields only about 2.24 RMS counts at the low point with 333 mV FS and half gain. Even 1 count of noise matters. These values are not product selections. Require synchronized high and low ranges or a qualified higher-resolution isolated transducer with explicit clipping, crossover, open-secondary safety, burden, phase and hot/cold saturation tests. Revisit 5, 8 and 12 for high-start headroom. Require VT insulation, saturation, calibration and phase response over real line frequency and harmonics. Do not infer dry running from current alone. Match intake depth, flow, hydraulic priming and pressure. Apply separate independent overload and phase protection. Confirm motor duty, acceleration, leads, capacitor system, starts/hour, cooling and rest interval for each physical installation.
