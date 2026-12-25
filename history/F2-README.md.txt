# MotorGuard X F2 • engineering handoff

25 December 2026   |   Private design review   |   **HOLD all 30 motors**

Open the [interactive board explorer](Board-explorer.html), [Altium workspace](CAD/MotorGuard-X-F2.DsnWrk), [design calculations](review/Engineering.md), [fault analysis](review/Risk.md) and [open evidence register](BLOCKERS.md). All rights reserved for original work. The archive contains review outputs only. No fabrication, installation, energizing, deployment or publishing is authorized.

## Decision

My engineering judgement is **7/10 for a pre-prototype review**. Evidence quality is strongest in connectivity, mechanical import and software regression. The main deductions are incomplete return-path and fixture coverage, unsettled power and transducer margins, and lack of an independently verified starter and protection implementation. These are technical gaps that prevent an 8/10 rating today. Production approval is withheld.

| Board | Components | Pins | Active nets | Minimum measured CAD gap | Altium ERC / DRC |
|---|---:|---:|---:|---:|---|
| [S1](reports/S1-Altium.txt) | 110 | 340 | 66 | 0.1814 mm | Clean |
| [T3](reports/T3-Altium.txt) | 126 | 372 | 74 | 0.1814 mm | Clean |
| [RX](reports/RX-Altium.txt) | 59 | 199 | 31 | 0.1900 mm | Clean |

F2 starts from the verified F1 public review baseline. All [911 pins](All-pins.csv) retain their assignments, including 90 unused positions. The native-file audit found one group for each active net. Two-layer plots agreed at the 4 µm comparison tolerance with the four isolated nonplated flashes per layer separately flagged. Drills, stencil, placement and 37 historical ERC paths were checked. All 166 simulated broken endpoints were detected. STEP reimport found zero invalid solids across 2,394 solid instances. F1 library and mechanical geometry are carried forward after checking the footprints, placements, pads, holes and bodies. Simplified bodies do not qualify the enclosure or a separate modem.

## What changed

* Widened [193 power segments](reports/Rails.csv) and tightened the clearance rule. Retained route centrelines, layer transitions, component positions and interfaces.
* Matched the current divider pairs at 1.80 kΩ, 0.1%. The earlier 1.82 kΩ trial missed an existing error limit. The final [7,424-frame test](verification/frame-summary.json) passed, along with 1,040 clipping cases and 640 each of forward, reverse and phase loss. Kept the 1 kΩ watchdog pull-down after rejecting 10 kΩ.
* Hardened installation-record validation against out-of-span calibration thresholds. [Rebuilt diagnostic software](reports/software-F2.txt) passed host, six ARM emulator runs, offline modem tests, journal interruptions, fleet simulations through 64 panels, TLS negative cases and browser checks. [17 sanitizer runs](reports/sanitize.txt) completed. The handset uses Roman Hindi. The browser supports English and Hindi. The builds lack a qualified field backend, trusted live data and deployment approval.
* Reran [30 profile reviews](Profile-review.csv), [50 operating points](Input-sweep.csv), [22 supervisor connections](Supervisor-review.csv) and [792 hypothetical CT combinations](review/CT-trials.csv), including 385 admitted to simulation. 18 starts are undocumented. Shakti 2, 5 and 7 have inconsistent published values. Waterman 28–30 are family proxies. The four unresolved CT grid cases are 19, 20, 24 and 25. Every entry in the [motor register](Motor-register.csv) is disabled.
* [54 farmer issues](Farmer-actions.csv) have 33 panel signals and 21 supplemental inputs. The test suite covers 594 rule inputs and all seven optional functions. Coverage includes partial and advisory responses. [Acceptance evidence](BLOCKERS.md) remains open for every field outcome.

## Cost decisions in INR

| Installed scope | F1 estimate | F2 same modem | F2 external LTE scenario |
|---|---:|---:|---:|
| S1 + RX | 84,893.40 | 83,657.22 | 67,881.22 |
| T3 + RX | 90,223.40 | 89,017.22 | 73,241.22 |
| S1 + T3 + RX | 146,008.58 | 144,817.40 | 121,153.40 |
| 30 panels + RX | 1,809,079.52 | 1,808,844.04 | 1,564,316.04 |

**No supplier quotes.** See [seven scopes including annual and option costs](reports/Costs.csv), [296 line items including external UPS](reports/Budget-parts.csv), [assumptions](inputs/Allowances.csv) and [external LTE scenario](reports/Carrier-option.csv). The F2 pack model reproduces all seven F1 totals before applying changes. GST coverage varies by listing. Freight, nonrecurring engineering, qualification, yield and unforeseen site work remain uncertain.

The conservative saving comes from the same NX4832T035 at [DNA Technology](https://www.dnatechindia.com/buy-led-oled-glcd-alpha-numeric-lcd-display-india/nextion-tft-touch-serial-hmi-display/nextion-3-5-inch-tft-touch-display-buy-india.html) for ₹4,187.82 including GST. Precision resistors use ₹15 each as an allowance. S1 and T3 alone rise ₹15 and ₹45. The three-board combined estimate saves ₹1,191.18. The [Graylogix indexed listing](https://www.graylogix.in/product/sim-a7672s-4g-lte-ttl-modem-without-gnss) suggests ₹1,200 for an A7672S TTL carrier. Add ₹1,200 per device for power, mounting and interface work. The listing needs reconfirmation. Its default 5 V logic is incompatible. Omit MD1 only under a separately reviewed external variant. Require verified 3.3 V UART, independent regulated supply, control and reset timing, antenna clearance, bands, AT compatibility, secure transport and current evidence. No simultaneous modem population. J10 on panels and J4 plus J6 on RX are candidates. No approvals or savings rely on removing independent protection.

## Reproduction

Use a disposable extracted copy and [verification instructions](verification/README.md). The inputs folder contains historical F1 evidence, including superseded figures. Root results and reports apply to F2. Historical supplier and manufacturer evidence remains dated as captured. No new OEM responses were assumed. See [license](LICENSE) and [third-party notices](NOTICE.md).
