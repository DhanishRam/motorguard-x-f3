# Starter and sensor review

**All 30 installations remain on hold.** The lab now distinguishes a missing measurement from a zero reading. It has no physical actuator, production ADC, contact monitor or real current-channel test source.

## Fault reproduced and corrected

The old T3 simulation treated any phase above 0.5 A as running if the auxiliary contact was active. With coherent voltage and simulated phase currents of 8, 0 and 8 A, it still reported a confirmed run after eight seconds. The revised code checks all three current channels. S1 checks its single channel. Each panel also requires a fresh starter observation.

| Observed condition in the lab | Controller response |
|---|---|
| Missing, stale or clipped current, or stale auxiliary status | Invalidate feedback, withdraw the full-control request and prevent a reset on bad data. |
| Some T3 phases carry current while others do not | Latch a fault. Do not infer the cause from the electrical readings alone. |
| All channels go quiet after unequal phase presence | Keep the stop state unconfirmed until a separate simulated channel check passes. Block reset through reboot. |
| Reference check succeeds | Keep the trip latched. Require a separate local reset and a new request. |
| Monitor or trip-only installation | Never request motor operation. Only trip-only mode requests an external trip. |

The simulation uses a 0.5 A threshold and an artificial 0 A and 8 A reference test. These are fixtures for the [regression checks](../reports/service.txt). They cannot establish a threshold for an actual motor. A disconnected sensor can produce the same output as zero load. Three zero readings and a failed auxiliary path can be indistinguishable from a stopped pump without independent diagnostics. A separate safety supervisor and hardwired stop remain essential.

## What the schematics establish

The [22-row register](../history/Supervisor-review.csv) compares both panel netlists against the logic terminals, pin numbers, biases and optically isolated outputs. J11.1 and J11.2 share the MCU run and watchdog nets. External loads, backfeed, cable faults, level limits and power sequencing must be checked before connection. J11.3 is pulled down. J11.4 is pulled up. J12.3 defaults low. Confirm how the actual starter supervisor treats open, shorted and unpowered connections. J26 and J27 are low-voltage signal contacts only.

### Driver margin remains open

Each run and permit circuit uses a 330 Ω resistor, TLP222A input LED and 2N7002 switch on the nominal 3.3 V rail. The priced [Diotec 2N7002 data sheet, page 2](https://diotec.com/request/datasheet/2n7002.pdf#page=2) specifies on-resistance at 5 and 10 V gate drive. The threshold test at 250 µA does not guarantee the switch drop at the actual logic level and LED current. A [candidate with a 2.5 V specification](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf) could be evaluated for Q3 and Q4. It has different ratings. No substitution has been made.

The [Toshiba data sheet](https://toshiba.semicon-storage.com/info/TLP222A_datasheet_en_20190617.pdf?did=17036&prodName=TLP222A#page=2) gives LED voltage at 10 mA. Using 1.15 V as an illustrative input, 3.3 V supply, ideal switch and 330 Ω gives 6.515 mA. The [three illustrative cases](Relay-scenarios.csv) span 5.251–7.499 mA. They do not bound the actual LED curve, switch drop or component variation. [Toshiba's photorelay guide, page 40](https://toshiba.semicon-storage.com/info/TLP222A_application_note_en_20240205_AKX01280.pdf?did=156465&prodName=TLP222A#page=40) uses 6.53 mA in an example for a 3 mA maximum trigger current, 85 °C and 100,000 hours. That example is a sensitivity comparison. The design's required temperature, lifetime, relay grade and load still need confirmation. Verify tolerances, GPIO voltage, startup state, leakage, response and ageing on both channels.

## Remaining motor evidence

The [Kirloskar catalogue copy, page 6](https://img2.exportersindia.com/product_images/bc-full/dir_51/1501044/tbl_spec_44414_p_1304667.pdf#page=6) lists approximately 6.5 A for KDS-112 at 210 V and 14 A for single-phase KDS-325++ at 230 V. The [alternate KDS catalogue copy](https://5.imimg.com/data5/PQ/JK/DQ/SELLER-2336542/monoblock-pump-set.pdf#page=1) shows the same table. This is historical secondary evidence. Both values are separately marked in [the variant review](Legacy-current.csv). The three-phase version of KDS-325++ requires separate data. The [KOS-538+ table](https://img2.exportersindia.com/product_images/bc-full/dir_51/1501044/tbl_spec_44414_p_1304667.pdf#page=4) concerns 415 V, while the selected [Kirloskar listing](https://eshop.kirloskarpumps.com/openwell-submersible-pump-kos-538-5-hp-three-phase-380-volts-size-65-mm-x-50-mm.html) says 380 V. That current was excluded.

The [sensor sensitivity table](../history/CT-sensitivity.csv) compares 20, 50, 100 and 150 A examples for each of the 18 unresolved starts. Counts per ampere reflect the 333 mV model and source impedance in the [electrical review](../history/F2-Engineering.md.txt). The quarter-load column uses the smallest available full-load reference. The multiple to nominal CT rating is the CT rating divided by the largest available running current. It is neither a motor starting multiple nor a sensor saturation threshold. Unknown currents stay blank or unknown. No protection settings or production selections were inferred.

Catalogue copy SHA-256 for the main [secondary source](https://img2.exportersindia.com/product_images/bc-full/dir_51/1501044/tbl_spec_44414_p_1304667.pdf) was `9d9dcf03bb42f26d69116576434d868294a47ce62a5886b18b688eb44bdb58d7`.

