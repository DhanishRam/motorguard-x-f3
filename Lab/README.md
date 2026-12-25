# MotorGuard X F3 lab

**Simulation only.** All 30 motor profiles remain on hold. This software has no motor interface. The test inputs, battery level, run limits and contact timing are invented for exercising the design. Keep the service on loopback and use one browser operator.

## Three-board demo

![Browser receiver and virtual ARM diagnostics](../portfolio/screenshots/three-board-lab.png)

The browser tracks both panels at once. S1 and T3 send binary status through the local TLS service. RX checks the data and returns receipts. Enable the ARM bench to see a second, independent pair of display messages from three emulated STM32 images. [How the bytes reach the UI](../engineering/Telemetry.md)

Use Node 24 and Python 3.13. From the **repository root** on macOS or Linux, create the environment outside the checked tree.

```sh
python3 -m venv ../mgx-env
. ../mgx-env/bin/activate
python -m pip install -r Lab/requirements-lab.txt
MGX_ARM=1 MGX_MEMORY=1 MGX_PY="$(command -v python)" node Lab/service/bridge.mjs
```

On Windows with PowerShell, use the same starting directory.

```powershell
py -3.13 -m venv ..\mgx-env
$env:MGX_PY = (Resolve-Path ..\mgx-env\Scripts\python.exe).Path
& $env:MGX_PY -m pip install -r Lab/requirements-lab.txt
$env:MGX_ARM = "1"
$env:MGX_MEMORY = "1"
node Lab/service/bridge.mjs
```

Open the [local receiver](http://127.0.0.1:47871/). Watch the two frame counters. Clear **Pump supply** for S1 and check that only the S1 ARM message changes to **NO SUPPLY SIGNAL**. Restore it and use **Switch pump** to repeat with T3. **Disconnect RX** interrupts the host simulation. The ARM bench has a separate stream. Stop with Ctrl+C.

The ARM option builds three temporary images and needs support for CPU emulation. Omit MGX_ARM to use just the bundled WebAssembly lab. MGX_MEMORY keeps the session in memory. No credentials, serial ports or cloud account are needed.

### Run the integration tests

In the activated macOS or Linux environment above, from the repository root, use these commands. The browser journey also requires a local installation of Chrome.

```sh
node Lab/service/check-telemetry.mjs
python -B Lab/firmware/virtual_uart.py
python -m pip install "$(grep '^playwright==' requirements.txt)"
export PLAYWRIGHT_PACKAGE="$(python -c 'import playwright,pathlib;print(pathlib.Path(playwright.__file__).parent/"driver/package")')"
export MGX_PY="$(command -v python)"
(cd Lab && node service/check-review.mjs && node service/check.mjs && node service/check-browser.mjs)
```

## Explore the simulation

As an alternative PowerShell launcher from the Lab folder, run `.\Start-Lab.ps1`, then visit [the local receiver](http://127.0.0.1:47871/). Stop with Ctrl+C. The service expires after ten hours. The included WebAssembly builds need Node 24 and Python with cryptography. Set MGX_PY to your Python executable if automatic detection fails.

1. Select North well, enter 5 litres and press **Review start**. Check the name and quantity, then confirm within eight seconds. Compare motor feedback, water flow and the total after the stop request. Repeated starts have a two-second simulated rest and an eight-start hourly limit.
2. Change to minutes or manual duration for a longer run. Try **Local stop** and **Disconnect RX** separately. Remote contact expires after about eight seconds without renewal. RX hides measurements during loss of contact. The separate simulator panel stays accessible. A remote Stop cannot isolate power.
3. Select South well, set tank level to 55%, arm filling and lower the level to 24%. The new demand starts a local cycle. Set 91% to stop it. Use Local stop to disarm. The fixture uses 25% and 90% with a simulated 1,000 L tank.
4. Try a missing tank reading in each installation. Restore a failed channel to Valid or the test condition to Normal, wait for stop feedback, then use Local reset. A fault clears only at the simulated panel. Start again or deliberately rearm.
5. Toggle pump supply, backup and panel link separately. Check events after reconnecting. In Optional modules, select the energy meter and compare a normal interval with a meter gap. A required valve must have a verified path.
6. In Monitor only or Trip only, toggle **External run feedback** to simulate an independently controlled motor. The panel never requests a start in these modes. A trip request and continued external motor feedback can appear together. Clear the fault and switch off the simulated feedback before attempting a reset. Excess pressure still blocks reset at rest.

The local process retains settings, faults, up to 64 events per pump, run hours, starts and water totals in out/retained.json. RX shows the latest 12 events. Interrupted jobs are marked incomplete at startup. The meter pairs energy and volume only across contiguous good samples. Set MGX_MEMORY=1 for a fresh temporary session. Simulated hardware inputs and authorization changes are session-only.

## Reproduce checks

Run `.\Run-Checks.ps1` to exercise the included WASM, synthetic panels and local TLS service. Add `-Rebuild` for the ARM relocatable objects, WASM and C unit checks using Zig 0.14.1 on PATH or the existing MGX build cache. Add `-Browser` for an isolated headless Chrome check with the ARM dependencies installed, Playwright resolvable from Node and port 47875 free. Output files are in out.

The portable C kernel makes permission, trip, contact, start-rate and tank decisions. The host-side panel in service/panel.mjs owns sampling, quality, jobs, energy, events and simulated faults. The browser receiver uses the C RX core via the bridge. The inherited ASCII display samples are reference fixtures only. ui/packs.js contains English and draft Hindi. Add a reviewed column and language name for a pilot language. Native display shaping, human translation review, drivers, nonvolatile storage, modem operation, measured tolerances, calibrated electrical and field sensors, validated protection settings, battery endurance and operator provisioning remain open.

Use the panel WebAssembly binaries and service from the same revision. The panel tick takes milliseconds for time and timeout, and hundredths of a percent for tank readings. The RX input helper still takes seconds. The simulator computes the last partial flow interval using its known 500 ms coast boundary. A physical installation would need reference measurements.

The TLS 1.3 clients use ephemeral identities and a local permission list. The separate HTTP preview checks host, origin and a per-process token. Any local user with access to this preview can change the fixture. No production security, measured power backup, reliability or field claims follow from this lab.

### Inherited diagnostics

The local simulation now uses synthetic coherent RMS frames, sampled phase order and J28 signal-quality checks. A stale remote permission drops the remote run. In the valve fixture choose A or B and confirm the same valve alone is open before enabling the zone requirement. A misrouted path latches a fault. Energy and diagnostic records are lab data. The 500 ms estimated residual-flow cutoff is a fixture assumption. See out/checks.txt for deliberate estimation errors and the uncompensated baseline.

## Motor interface regression

The 64-sample RMS kernel now subtracts the frame mean and returns fractional counts in units of 1/256. The lab fixture retains its generic 10 A assumption. Run the parent verification/register.py with Node available to test the actual WebAssembly against the separate catalogue cases. See [Electrical review](../README.md).

## Checking starter feedback in the local simulation

Select T3, wait for the simulated full-control panel to settle and start the local fixture. Under Fault injection choose Unequal phase presence. State becomes unknown, the request drops and Local reset is blocked. Set Test condition back to Normal. Select Simulate current-channel check, then Local reset. The motor stays stopped until a fresh request. No test signal reaches physical equipment. Missing, stale, clipped and unavailable feedback cases are also available. See the [results and hardware limits](../review/Panel-feedback.md).

## Interlock regression

Select either simulated panel and inject **Bypass live** or **Load-side proof missing**. The interlock blocks the indication of electrical idle, start and in-fault reset. Restoring the normal fixture leaves a latched fault until local reset. That reset acknowledges a simulated interlock only. The new idle label explicitly says isolation is unverified. See the [independent observer experiment](../engineering/Design-review.md).
