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
| D | Untested | Hierarchy, custom symbols and footprints need manual validation in those editors. |
| E | Partial | Identity and parity tested before handoff. F8 layout preservation and returning edited native data to Basic remain open. Native files become authoritative. |
| F | Partial | Import examples/pair/pair.kicad_pcb and open Inspect → Pair length and skew. DATA has two routed 30 mm traces. For 29.9–32 mm and 0.1 mm skew expect zero findings. Set minimum to 31 for two length errors. Moving the second endpoint and pad by 1 mm yields a skew violation. Downloaded rules are separate from fabrication. No coupled router or automatic tuning in Basic. An exploratory 2 mm uncoupled-length limit flagged the entire 30 mm run. Coupling remains unresolved. |
| G | Passed on bridge | Front copper without vias in a two-layer container, and 2, 4, 6 and 8 copper layers. No multilayer impedance, return-path or fabrication qualification. |
| H | Failed readiness | ESP32-WROOM-32E and ESP32-S3-WROOM-1 are unwired module drafts with 39 and 41 numbered pins and antenna keepouts. ERC findings remain, as do DRC violations. Power, straps, RF clearance, firmware and hardware need design and verification. Do not fabricate. |
| I | Partial | Installed Debian catalog contains 22,078 symbol entries and 14,663 footprint entries. Tests compare numbered pin and pad sets plus selected functions for Uno R3, Nano v3.x, Raspberry Pi Pico, L293D and MPU-6050. Catalog size is independent of tested compatibility. No robotics physics. |
| J | Partial | Native ngspice passive networks and a generic NPN switch fixture with 101 DC points. No arbitrary active-circuit translation or mixed-signal co-simulation. |
| K–L | Passed for virtual Uno examples | AVR8js 0.21.2 runs compiled ATmega328P Intel HEX in a worker at 16 MHz virtual time. D13 blink, PD2 active-high button, ADC0 threshold, UART transmit and malformed HEX rejection tested. Edit and export C, compile externally, then import HEX. No bundled compiler, ESP emulator, device flashing or hardware validation. |
| M | Partial | Icarus Verilog 12 exercises all four AND vectors. Digital Logic reads scalar VCD, including compatible traces saved from SiliconLab. Mapping is restricted to the provided two-input AND and SN74LVC1G08DBVR. KiCad verifies the generated netlist, physical pins, routing and DRC. No live SiliconLab session, general synthesis or HDL execution in Studio. |
| N | Passed for four patterns | AI Designer uses offline rules without credentials or a cloud provider. Try “5V LED at 5mA”, “5V divider”, “5V RC filter” or “and gate”. Review calculations, parts and nets before replacing the Basic sheet. No free-form inference. |
| O | Partial | Import examples/indicator.kicad_pcb and use 3D → KiCad assembly STEP + PNG. Local model hashes, references J1, D1 and R1, model names and PNG signature checked. Other paths rejected. Interactive orbit uses simplified geometry. |
| P | Partial | Digital PDF geometry, mirroring and drill artwork tested. Print at actual size with scaling disabled. Measure the reference and lead pitch on paper before transfer. |
| Q | Experimental | CNC Milling compares absolute metric KiCad Excellon with round pads on one rectangular two-layer board. Six indicator holes matched. Test rejects invalid tool, travel, depth and feed. One tool per output. G54 origin lower left, Z zero at stock top, positive up. Machine limits and fixtures require independent review. Simulate offline only. No machine link, slots, vias, isolation or outline milling. |
| R | Passed on fixtures | Linked fabrication archive, KiCad plots, drills, BOM and exchange structure tested. Independent CAM and board-house review outstanding. |
| S | Partial | Project lease, lock detection, backup and working-board recovery. No exhaustive crash, concurrent external editor or consumer-profile restore tests. |
| T | Windows | See build evidence below. |
| U | Partial | Offline Node qualification accepts Ed25519 manifests using ephemeral keys. Tests reject bad signatures, stale candidates, wrong target, path substitution, corruption and incompatible deltas. Staging keeps a previous candidate and verifies it on rollback. Single trusted writer assumed. No installer execution, installed-system rollback, production trust root or unattended update. Desktop stable metadata check is manual. |
| V | Partial | Core fixtures use local engines. Optional update lookup requires network. Clean offline laptop acceptance remains open. |
| W | Partial | Chromium checks document width at 1366×768 and 1920×1080 and uses Ctrl+K, workspaces and sidebar actions. Windows scaling, accessibility and long-session ergonomics require review. |

## Application captures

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

For Debian 13 follow scripts/setup.sh, activate scripts/activate and install requirements-dev.txt into .venv. Use Node 24 and system Chromium. Run the following from the repository root. Keep the local server running in a separate shell for the browser scripts.

```sh
npm run build
.venv/bin/python -m pytest -q
node tests/avr.mjs
node tests/updates.mjs
iverilog -g2012 -o /tmp/pcb-gate logic/and.v logic/testbench.v
(cd /tmp && vvp /tmp/pcb-gate)
# With bash scripts/start.sh running
node tests/browser.mjs
node tests/capture.mjs
node tests/desk.mjs
```

The Windows workflow verifies upstream download hashes, builds a per-file PAYLOAD.csv, collects license texts and source archives and recomputes SHA256SUMS.txt. These checks establish local integrity only. All binary upload steps remain disabled. Missing corresponding-source evidence, native workflow acceptance, laptop migration and recovery validation, incomplete ESP designs and unsigned distribution prevent a stable release.

### Results on the development branch

The application UI and worker at b74c0f1 passed **50 local pytest cases** with ten deprecation warnings, including the KiCad SWIG warning. TypeScript and Vite, the three Chromium suites, AVR tests, update staging and the Icarus bench passed locally. One browser launch during a concurrent rebuild timed out at initial load. Both capture and routing passed on a fresh run after the build. Installer changes at 8d4f33e leave the UI and worker unchanged.

A separate Chromium profile test built the original v0.2.0 frontend from fb0e074, served its assets on the same local origin as the new frontend and used the current worker. It saved the LED board, light theme, unit price 1.25, stock 47, alternate text and a named revision. After reloading with current assets it verified the stored values, switched to the signal bridge and restored the named revision from IndexedDB. The recovered board and stored settings matched byte for byte. This checks data compatibility independently of Windows installation.

To repeat the profile test, build both interfaces in separate directories with npm ci and npm run build. Use the current local worker, a fresh browser profile and the same URL throughout. For the first load serve the old index and asset files. Set the example values above, then save a named revision. Switch to current assets, reload, inspect the recovered board and BOM, switch boards and restore the named revision. Compare the pcb.v1, stock.v1 and theme keys before and after. Keep the version of the program directory separate from the user profile.
