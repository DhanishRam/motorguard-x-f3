# Altium design index

[Visual board tour](../portfolio/Gallery.md) · [Open the F3 workspace](MotorGuard-X-F3.DsnWrk) · [Native run record](../engineering/Altium.md) · [Design changes](../engineering/Hardware.md)

Download the entire repository to preserve the relative project paths. In Altium Designer, open the workspace or an individual project from a disposable copy. GitHub stores the binary design files here. The [33 Altium screenshots](../portfolio/Gallery.md) and [component browser](../Board-explorer.html) let reviewers inspect the design without an Altium installation.

| File or report | Single phase | Three phase | Receiver |
|---|---|---|---|
| Project | [S1 · PrjPcb](MGX-S1-F3/MGX-S1-F3.PrjPcb) | [T3 · PrjPcb](MGX-T3-F3/MGX-T3-F3.PrjPcb) | [RX · PrjPcb](MGX-RX-F3/MGX-RX-F3.PrjPcb) |
| Schematic | [S1 · SchDoc](MGX-S1-F3/01_MGX-S1-F3.SchDoc) | [T3 · SchDoc](MGX-T3-F3/01_MGX-T3-F3.SchDoc) | [RX · SchDoc](MGX-RX-F3/01_MGX-RX-F3.SchDoc) |
| Board layout | [S1 · PcbDoc](MGX-S1-F3/MGX-S1-F3.PcbDoc) | [T3 · PcbDoc](MGX-T3-F3/MGX-T3-F3.PcbDoc) | [RX · PcbDoc](MGX-RX-F3/MGX-RX-F3.PcbDoc) |
| Footprint library | [S1 · PcbLib](MGX-S1-F3/MGX-S1-F3.PcbLib) | [T3 · PcbLib](MGX-T3-F3/MGX-T3-F3.PcbLib) | [RX · PcbLib](MGX-RX-F3/MGX-RX-F3.PcbLib) |
| Output job | [S1 · OutJob](MGX-S1-F3/MGX-S1-F3.OutJob) | [T3 · OutJob](MGX-T3-F3/MGX-T3-F3.OutJob) | [RX · OutJob](MGX-RX-F3/MGX-RX-F3.OutJob) |
| Mechanical envelope | [S1 · step](MGX-S1-F3/MGX-S1-F3.step) | [T3 · step](MGX-T3-F3/MGX-T3-F3.step) | [RX · step](MGX-RX-F3/MGX-RX-F3.step) |
| Electrical rules | [S1 · ERC](MGX-S1-F3/Project%20Outputs%20for%20MGX-S1-F3/Checks/ERC/MGX-S1-F3.html) | [T3 · ERC](MGX-T3-F3/Project%20Outputs%20for%20MGX-T3-F3/Checks/ERC/MGX-T3-F3.html) | [RX · ERC](MGX-RX-F3/Project%20Outputs%20for%20MGX-RX-F3/Checks/ERC/MGX-RX-F3.html) |
| Layout rules | [S1 · DRC](MGX-S1-F3/Project%20Outputs%20for%20MGX-S1-F3/Checks/DRC/MGX-S1-F3.html) | [T3 · DRC](MGX-T3-F3/Project%20Outputs%20for%20MGX-T3-F3/Checks/DRC/MGX-T3-F3.html) | [RX · DRC](MGX-RX-F3/Project%20Outputs%20for%20MGX-RX-F3/Checks/DRC/MGX-RX-F3.html) |
| Export folder | [S1 · Checks](MGX-S1-F3/Project%20Outputs%20for%20MGX-S1-F3/Checks) | [T3 · Checks](MGX-T3-F3/Project%20Outputs%20for%20MGX-T3-F3/Checks) | [RX · Checks](MGX-RX-F3/Project%20Outputs%20for%20MGX-RX-F3/Checks) |
| Component list | [S1 · BOM.csv](MGX-S1-F3/engineering/BOM.csv) | [T3 · BOM.csv](MGX-T3-F3/engineering/BOM.csv) | [RX · BOM.csv](MGX-RX-F3/engineering/BOM.csv) |
| Layout data | [S1 · board.json](MGX-S1-F3/engineering/board.json) | [T3 · board.json](MGX-T3-F3/engineering/board.json) | [RX · board.json](MGX-RX-F3/engineering/board.json) |

## Reading an export

Each **Checks** folder contains the native ERC and DRC HTML, a compiled P-CAD netlist, Gerber layers, drill records and pick-and-place data. Open the HTML locally to see the formatted reports. The [run inventory](../reports/Altium-files.csv) records original file hashes. The [redaction ledger](../reports/Path-edits.csv) identifies changes to workstation paths in this copy.

1. Select a component in the [gallery](../portfolio/Gallery.md). Find its board, reference and pin in [All-pins.csv](../All-pins.csv). Compare the schematic, layout and compiled assignments.
2. Inspect the corresponding routing in the PCB document. Check the [CAM comparisons](../reports/CAM.csv) and [minimum gaps](../reports/Gaps.csv) alongside the native DRC.
3. Compare the part with the [assembly register](../manufacturing/Routing.csv). The MD1 placement datum remains unresolved on all boards. STEP bodies approximate envelopes and omit full mating and enclosure geometry.

**Engineering review only.** These are historical checking outputs. Fabrication and assembly remain on hold. See the [open decisions](../BLOCKERS.md) before interpreting the results.
