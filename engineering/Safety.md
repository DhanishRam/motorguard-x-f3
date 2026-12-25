# Functional safety and installation boundary

**Current decision** · [Protection, starting evidence and degraded backup](Design-review.md). The new review supersedes earlier estimates where marked.

[Latest firmware, evidence and operating limits](Offline-review.md)

**Release decision • HOLD. No SIL, PL, protection credit, certification or suitability is claimed.** These are design requirements for assessment by a qualified panel designer and competent safety reviewer. There is no approved starter schematic or site coordination study. No physical action is authorized.

```mermaid
flowchart TD
 I[Lockable local isolation] --> F[Coordinated fault protection]
 F --> D[Independent means of removing energy]
 D --> K[Rated starter]
 K --> M[Motor]
 E[Local stop and emergency circuit] --> S[Independent safety and protection chain]
 O[Overload, earth leakage, phase and supply protection] --> S
 H[Reset, local priority and restart inhibit] --> S
 S --> D
 S --> K
 A[Current plus mirror feedback] --> S
 A --> B[Monitoring panel]
 B -. Unqualified request only .-> H
```

## Safety functions and fault tree

Unintended rotation requires available energy AND a path to the load AND effective torque. A dangerous path can be caused by spurious authority with failed independent inhibit, an already closed or welded final element without independent interruption, or wiring that bypasses the chain. Common causes include the shared MCU, common 3.3 V rail, a shorted harness and a misconstrued feedback contact. Two GPIOs do not supply independent coverage.

Failure to stop on demand can follow a missed demand, logic that fails to revoke, a final element unable to open, alternate energy or excessive coast time. Acknowledgement can be correct even when the motor continues running. Verify actual motion and pressure risks independently. A lost notification can follow power, carrier, credential, time, display or operator failure. No diagnostic message receives credit in the safety calculation.

| Requirement | Intended behavior | Evidence for closure |
|---|---|---|
| SF1 Local priority | Local stop and manual isolation override every remote request. Reset only clears a latched condition. No restart after reset, contact bounce, restoration or reconnect. | Rated wiring, independent release path, hazard-derived stop time and deliberate new-demand tests |
| SF2 Fault disconnection | Independent short-circuit, thermal overload, residual-current and applicable phase/sequence protections remain effective with every F3 device absent. | Earthing and prospective fault study, actual cables and declared coordination tables for the starter, branch protection, overload class and motor duty |
| SF3 Weld and failure to start | Request off with continuing current or contradictory feedback is unconfirmed and latched. Independent interruption must handle a welded element. Missing feedback must never count as off. | Qualified contact architecture, mirror-contact behavior, opening time, independent energy removal and subsequent proof test |
| SF4 Control failure | Loss of MCU progress, logic supply or independent supervision withdraws authority. A failed driver must not defeat the independent chain. | Stuck-high/low, reset release, open/short, cross-short and repeated brownout tests, including common faults |
| SF5 Communications | Stale status becomes unknown. No queued start after recovery. Loss of lease revokes a simulated remote run. The field loss policy requires site hazard review. | Timestamp, lease expiry, wrong-site, delayed acknowledgement and network outage records |
| SF6 Sensing | Reject absent, saturated, swapped, stale or inconsistent feedback. Require independent protection and a qualified local reset after disagreement. | Reference instruments, sensor power sequencing, channel identification, partial phase and fault-injection evidence |

S1/T3 J11 exposes request, watchdog, auxiliary, fault and return. J12 exposes mode, start, stop status, reset and return. J28 provides status inputs. J26 and J27 use [TLP222A photorelays](https://toshiba.semicon-storage.com/info/TLP222A_datasheet_en_20190617.pdf?did=17036&prodName=TLP222A). Reserve them for a qualified signal interface. There is no validated coil circuit. J11 logic and the RX stop request cannot replace a hardwired emergency function. The [FMEA](../reports/Risks.csv) tracks severity, existing control, action and owner. No numerical risk priority, MTBF or probability is credible without field data, mission profile and failure distributions.

## Standards and regulatory screening

Reviewed 25 December 2026. Applicability depends on whether the offered article is a component, panel, machine, radio product or battery system. Identify the exact economic operator, installation state, earthing system and product class, then check current amendments, mandatory orders and local inspector requirements.

* Check the [CEA electrical safety regulations and amendments](https://cea.nic.in/regulations-subcategory/319e134b-14e8-4629-9ef8-ff1c5c4e86bd?lang=en) for the Indian installation. Review IS 732 wiring and IS 3043 earthing with the [BIS standards service](https://standards.bis.gov.in/). Require state utility and electrical inspector review as applicable.
* For the starter, review [BIS implementation guidance for IS/IEC 60947 Part 4 Section 1](https://www.services.bis.gov.in/tmp/Circular_kJzt_2025-01-15.pdf) and the [IEC motor-starter standard](https://webstore.iec.ch/en/publication/74487). Confirm Indian adoption, edition and order scope separately. For assemblies evaluate [IEC 61439-1](https://webstore.iec.ch/en/publication/32338) with the appropriate product part. Verify fault withstand, temperature rise, protective bonding and segregation.
* If the installation is machinery, assess [IEC 60204-1](https://webstore.iec.ch/en/publication/26037) for electrical equipment and [IEC 62061](https://webstore.iec.ch/en/publication/59927) for safety-related controls. Hazard analysis must determine any required integrity, architecture and independent validation.
* Establish insulation distances from actual working and impulse voltages, pollution, material group and altitude under the applicable product standard and [IEC 60664-1](https://webstore.iec.ch/en/publication/59671). Consider [IEC 60529](https://webstore.iec.ch/en/publication/2452) for complete enclosure ingress testing. Review applicable product-family EMC standards first, then [industrial immunity](https://webstore.iec.ch/en/publication/25630) and [emissions](https://webstore.iec.ch/en/publication/26622) if the environment and scope match. Include ESD, EFT, surge, radiated and conducted RF, dips and power interruption at actual ports.
* Check [TEC MTCTE](https://www.mtcte.tec.gov.in/aboutMTCTE) for exact notified equipment and [DoT WPC ETA](https://www.eservices.dot.gov.in/equipment-type-approval-eta) for applicable radio functions, particularly any licence-exempt interface. LTE component marketing cannot prove Indian end-product approval. For RX assess [IEC 62133-2](https://webstore.iec.ch/en/publication/70017), Indian portable lithium battery requirements, transport and waste obligations with the selected pack supplier. Do not assume a module certificate transfers.
