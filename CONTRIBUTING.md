# Reviewing a change

This public design study has no production release path. Keep motor profiles disabled and run tests in an isolated checkout. Never commit credentials, private paths, firmware signing material or real serial-level records. See [security and safety](SECURITY.md).

## Local checks

Run from a clean repository root with Python 3.11+, Node 24 and Clang. These checks are also in the [read-only workflow](.github/workflows/review.yml). Every build uses temporary test outputs. An unchanged checkout should pass without adding files.

```sh
python3 -B verify.py
python3 -B tools/repository.py
python3 -B tools/snapshot.py --check  # In a Git checkout
python3 -B tools/production.py --check
python3 -B tools/traveler.py --test
python3 -B tools/walkthrough.py
python3 -B tools/plates.py --check
python3 -B tools/portable.py
node Lab/service/check-telemetry.mjs
```

The workflow also installs the [lab dependencies](Lab/requirements-lab.txt) and Playwright in a temporary environment for the [three-board integration tests](engineering/Telemetry.md).

The [complete replay](engineering/Validation.md) additionally needs the pinned Python dependencies, Node, Chrome, Clang, ngspice and ARM emulation support. It rebuilds diagnostics and reruns the simulations in a temporary directory. The saved Altium outputs are examined offline. Regenerating the native checks requires a separately configured editor and new fingerprints.

## Evidence affected by an edit

| Edit | Reproduce or review |
|---|---|
| Schematic, PCB, footprints, rules or job | Native checks, schematic and layout comparison, netlist, plots, drill, placement and component reconciliation. Never reuse the prior approval state. |
| Generated illustrations | Run `python3 -B tools/plates.py` from the repository root and inspect the images and labels. |
| Manufacturing assumptions | Review source tables and units, run `python3 -B tools/production.py --write` in a disposable copy and inspect all changes. Retain negative cases. |
| Firmware or thresholds | Rebuild and rerun C, browser and ARM scenarios. Record an adverse case before the fix and a positive control afterward. |
| Dashboard | Regenerate with `python3 -B tools/dashboard.py` and run `python3 -B tools/ui_test.py` at both widths. |
| Procurement or budget | Keep manufacturer evidence, commercial assumptions and approval status separate. Reconcile part, package, application stress and installed cost. |

The root SHA256SUMS.txt represents **one reviewed snapshot**. For an intentional change, inspect the full staged diff and rerun affected checks. Use `python3 -B tools/snapshot.py --write` only after staging the intended files. It hashes staged bytes, skips the root manifest itself and refuses unstaged differences in tracked files. Review and stage the new manifest separately, then run the local checks again. A new checksum establishes byte identity only.

Retain any failure that changes an engineering decision. A review should identify the affected board, exact part or net, evidence, assumptions, expected failure behavior, remaining risk and rollback revision. Motor and safety decisions require independent qualified review beyond this repository.
