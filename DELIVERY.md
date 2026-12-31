# PCB Studio engineering handoff

**0.3.0 development branch, targeting 1.0.** This build does not qualify as a stable release or release candidate. [Draft PR 1](https://github.com/RajputDhruv444/pcb-studio/pull/1) remains open. No user action is needed to keep the existing installation. Wait for a cleared build before upgrading.

- [KiCad 9.0.2 feature matrix](KICAD_FEATURE_PARITY.md) covers Basic and the intended owner of each Professional operation. [Native handoff](NATIVE_INTEGRATION.md) explains the project boundaries.
- [Blank sheet walkthrough](docs/USER_GUIDE.md) covers the LED example. Save a project before changing sheets. For manufacture, use the linked package and inspect ERC, DRC, parity, plotted copper and drills against your actual fabricator rules. An ordinary board import lacks project rules.
- [Redistribution review](REDISTRIBUTION.md) and [third-party notices](THIRD_PARTY.md) describe the release gate. Original application source is available on the branch. Complete corresponding source for the Windows payload still needs reconciliation with shipped binaries.

## Engineering acceptance

| ID | Result | Reproducible scope and limitations |
| --- | --- | --- |
| A | Passed for flat capture | Chromium creates, wires, saves and reopens J1, R1 and D1 from blank. Export before replacing a sheet. |
| B | Passed on fixtures | KiCad ERC, XML pin mapping, placement, Freerouting DSN and SES, DRC and linked project parity. Changed values are rejected. A connected graph cannot certify electrical suitability. |
| C | Partial | Professional stages a project for the bundled manager. Windows tests exercise native windows on a disposable copy. Advanced tools use separate native windows. |
| D | Partial | Professional exports one selected child group with sheet pins, linked PCB, local libraries, reports and PDF. tests/test_sheet.py reopens the archive, checks parity and tracks and renders two symbols and three footprints. Repeated sheets and native custom editing remain open. |
| E | Partial | Review linked value and whole-net changes with backup. Native flat file comparison rejects stale pairs and foreign identities. Tests preserve placement and traces. Native F8 and topology edits remain unqualified. |
| F | Partial | Inspect → Pair length and skew checks KiCad length, gap, width, skew and uncoupled length. examples/fanout.kicad_pcb routes six segments at 30.4142 mm per side. A 1 mm uncoupled limit rejects the route. Only aligned front pad pairs without existing pair tracks or zones. No obstacle shove or automatic tuning. |
| G | Passed on bridge | Front copper without vias in a two-layer container, and 2, 4, 6 and 8 copper layers. No multilayer impedance, return-path or fabrication qualification. |
| H | Partial | Separate 60 × 44 mm UART carriers for WROOM-32E and S3-WROOM-1 include decoupling, reset RC, boot, UART, IO4, antenna exclusion and ground fill. Both tested with zero ERC findings, parity errors, DRC errors and opens. Trimmed silk produces a library mismatch warning. Requires external regulated 3.3 V ≥500 mA and 0.2 mm drill support. USB, RF, power integrity and physical validation remain open. |
| I | Partial | Installed Debian catalog contains 22,078 symbol entries and 14,663 footprint entries. Tests compare numbered pin and pad sets plus selected functions for Uno R3, Nano v3.x, Raspberry Pi Pico, L293D and MPU-6050. Catalog size is independent of tested compatibility. No robotics physics. |
| J | Partial | ngspice passive RLC, diode and LED examples and NPN and NMOS DC fixtures. No arbitrary active-circuit translation or mixed-signal co-simulation. |
| K–L | Partial | Debian lab compiles restricted AVR C with avr-gcc and runs HEX in AVR8js. Blink, button, threshold, serial and ADC-controlled servo pulses checked. Espressif GCC and QEMU run the supplied UART controller on ESP32 and S3. tests/test_tools.py verifies position limits, reversals and 64 commands per boot. Windows compiler packs, ESP-IDF, radio, physical motion and flashing remain open. |
| M | Partial | Scalar SiliconLab interchange and VCD viewer. Yosys checks restricted two-input combinational logic and truth vectors. AND, NAND, NOR, OR and XOR map to SN74LVC1G devices with KiCad pin and routing checks. No live SiliconLab session or general netlist mapping. |
| N | Partial | Offline patterns plus E24 tolerance search and ngspice checks for loaded dividers and high/low-pass filters. Try “12V to 3.3V divider into 100k”. No general AI model. |
| O | Partial | 18 pinned KiCad STEP models. Assembly exports checked on the indicator and S3 carrier. Interactive orbit uses simplified geometry. Missing models are not substituted. |
| P | Partial | Digital PDF geometry, mirroring and drill artwork tested. Print at actual size with scaling disabled. Measure the reference and lead pitch on paper before transfer. |
| Q | Experimental | Dry run only. Excellon indicator drill check, front and mirrored rear isolation from KiCad polygons and tabbed rectangular perimeter passes. tests/test_milling.py exercises geometry and limits. Milling includes stock margin in the origin unlike drilling. Do not combine files without re-registration. No zones, vias, machine link or fixture qualification. |
| R | Passed on fixtures | Linked fabrication archive, KiCad plots, drills, BOM and exchange structure tested. Independent CAM and board-house review outstanding. |
| S | Partial | Project lease, lock detection, backup and working-board recovery. No exhaustive crash, concurrent external editor or consumer-profile restore tests. |
| T | Windows | See build evidence below. |
| U | Partial | Offline Node qualification accepts Ed25519 manifests using ephemeral keys. Tests reject bad signatures, stale candidates, wrong target, path substitution, corruption and incompatible deltas. Staging keeps a previous candidate and verifies it on rollback. Mock download tests check signed size, digest and redirect allowlist before staging. Single trusted writer assumed. No installer execution, installed-system rollback, production trust root or unattended update. Desktop stable metadata check is manual. |
| V | Partial | Core fixtures use local engines. Optional update lookup requires network. Clean offline laptop acceptance remains open. |
| W | Partial | Chromium checks document width at 1366×768 and 1920×1080 and uses Ctrl+K, workspaces and sidebar actions. Windows scaling, accessibility and long-session ergonomics require review. |

## Application captures

[Professional project export](docs/professional.png) · [Xtensa UART lab](docs/xtensa.png)

These are actual Chromium captures of the shared interface, without Windows chrome.

[Sheet](docs/sheet.png) · [Library](docs/library.png) · [SPICE](docs/lab.png)

![Routed indicator board](docs/workspace.png)

![AVR firmware controls and output](docs/firmware.png)

## Manual qualification on a disposable Windows copy

1. Open the Basic LED example, save the project and generate the board. Record the position, orientation and connections of R1 and count the existing tracks. Continue from Basic into a fresh folder in Professional. In the manager open both editors. Change only R1's value to 510 Ω, save and press F8 in PCB Editor. Inspect the change list before applying. Expect the same reference, location, orientation and routing. Reopen the project and rerun parity and DRC. Reject unexpected removals. Preserve the original Basic copy.
2. In a separate native test project create a child sheet with IN and OUT hierarchical labels and a resistor in series. Connect both parent sheet pins to a two-pin connector. Save and reopen. Create a project-only symbol and footprint library. Copy a two-pin resistor and its axial footprint into them, change their descriptions, assign them and run ERC and F8. Check pin 1 and 2, library links and project reopening from a copied directory.
3. Copy examples/pair to a writable local folder. Open pair.kicad_pro through Professional. Compare native DRC to Basic. On a copy remove the two segments, reroute DATA_P and DATA_N as a pair, tune length and skew, then reopen. Confirm no open nets and inspect the actual geometry. Review coupling separately. This synthetic fixture is for rule checks only.
4. Close all editors. Verify that a busy project cannot be opened twice, inspect the project ZIP under local app data and restore it to a separate directory. Compare files before editing. Test at 100% and 150% display scaling, offline. Check dialog focus and shortcuts. No consumer acceptance is inferred from unattended CI.

## Upgrade from the agreed v0.2.0 baseline

**No current download is authorized.** These steps apply once a trusted build has cleared the release gate. The version installed on the laptop is unconfirmed. No intermediate preview is required for the tested baseline.

1. In Windows Installed apps or the Properties → Details tab of PCB-Studio.exe, check the file version. Keep the previous installer. Export important projects, boards, inventory and revisions. Close Studio and all native editors. Make a separate copy of project directories and %LOCALAPPDATA%\PCB Studio, including Profile. Keep these outside the installation directory.
2. Use the approved **PCB-Studio-Setup-x64.exe** for the same Windows account. Verify its provenance and compare the SHA-256 digest to a trusted release manifest. Do not bypass Windows protections. Use Microsoft's Evergreen WebView2 if needed. Keep the detected directory, including a custom path. No uninstall first. Cancel if the directory is wrong or the installed version is unrecognized.
3. The installer uses the existing Inno application ID, checks the executable version and copies Profile, KiCad and Professional folders when present into %LOCALAPPDATA%\PCB Studio backups under a timestamp. Each copied file is checked by SHA-256. It stops on copy errors or reparse points. This can require additional disk space. External project folders remain the user's responsibility. Keep backups private.
4. Launch from each shortcut and verify recovery, settings, inventory and revision history. Save a new project copy, reopen it and run ERC and DRC. Keep backups until those checks pass. If installation is interrupted, close all tools and repair with the trusted full setup. For rollback, preserve new work separately, reinstall the prior trusted version into a clean folder and restore the closed application's matching profile and project copies. Do not overwrite the only copy of a newer project.
5. The incremental **PCB-Studio-Update-x64.exe** reuses the installed libraries and engines after a subset of version and hash checks. Use full setup for this migration. The portable ZIP is for a separate extraction and shares per-user state. Optional compiler, library, simulation, CAM and model packs are unavailable. No setup, portable, incremental, checksum or upstream archive is being offered for download.

## Build evidence

For Debian 13 follow scripts/setup.sh, scripts/lab-tools.sh and scripts/xtensa-tools.sh in order, activate scripts/activate and install requirements-dev.txt into .venv. Use Node 24 and system Chromium. Run the following from the repository root. Keep the local server running in a separate shell for the browser scripts.

```sh
npm run build
.venv/bin/python -m pytest -q
node tests/avr.mjs
node tests/updates.mjs
node tests/download.mjs
iverilog -g2012 -o /tmp/pcb-gate logic/and.v logic/testbench.v
(cd /tmp && vvp /tmp/pcb-gate)
# With bash scripts/start.sh running
node tests/browser.mjs
node tests/capture.mjs
node tests/desk.mjs
```

The Windows workflow verifies upstream download hashes, builds a per-file PAYLOAD.csv, collects license texts and source archives and recomputes SHA256SUMS.txt. These checks establish local integrity only. All binary upload steps remain disabled. Missing corresponding-source evidence, native workflow acceptance, laptop migration and recovery validation, unqualified ESP hardware and unsigned distribution prevent a stable release.

### Results on the development branch

At 2e1a4f8 the combined suite passed **79 local pytest cases** in 342.84 seconds with ten warnings. The production frontend build, three Chromium suites, AVR tests and update tests passed. [Windows x64](https://github.com/RajputDhruv444/pcb-studio/actions/runs/53004116414), [Linux push](https://github.com/RajputDhruv444/pcb-studio/actions/runs/53004116458) and [Linux PR](https://github.com/RajputDhruv444/pcb-studio/actions/runs/53004121596) passed. Windows exercised wheel inventory and the disposable v0.2.0 migration. These checks do not qualify a release or verify a particular laptop.

The application UI and worker at b74c0f1 passed **50 local pytest cases** with ten deprecation warnings, including the KiCad SWIG warning. TypeScript and Vite, the three Chromium suites, AVR tests, update staging and the Icarus bench passed locally. One browser launch during a concurrent rebuild timed out at initial load. Both capture and routing passed on a fresh run after the build. Installer changes at 8d4f33e leave the UI and worker unchanged.

A separate Chromium profile test built the original v0.2.0 frontend from fb0e074, served its assets on the same local origin as the new frontend and used the current worker. It saved the LED board, light theme, unit price 1.25, stock 47, alternate text and a named revision. After reloading with current assets it verified the stored values, switched to the signal bridge and restored the named revision from IndexedDB. The recovered board and stored settings matched byte for byte. This checks data compatibility independently of Windows installation.

To repeat the profile test, build both interfaces in separate directories with npm ci and npm run build. Use the current local worker, a fresh browser profile and the same URL throughout. For the first load serve the old index and asset files. Set the example values above, then save a named revision. Switch to current assets, reload, inspect the recovered board and BOM, switch boards and restore the named revision. Compare the pcb.v1, stock.v1 and theme keys before and after. Keep the version of the program directory separate from the user profile.
