# Native integration checkpoint for the 1.0 target

**Release blocked.** The application still reports the 0.3.0 development baseline. Prior 0.3.0 downloads predate this integration. The current workflow builds and checks packages internally and disables artifact upload. No final installer is available.

## Ownership and workflow

The Windows host serves Basic and Professional from the same local interface. The browser developer server can exercise the worker but cannot start desktop tools. Keep the version-pinned engines together. The workflow extracts KiCad 9.0.2 from its verified official x64 payload. Professional mode uses the child process boundary and genuine files. Reparenting a native window into WebView2 would not provide a supported project or undo transaction. Standalone launches of two independent editors lose manager context. Production therefore opens the project manager, where both editors can participate in native update and cross-probe operations.

1. In Basic, save the working project. Draw the LED circuit or use the LED template. Generate a PCB. Leave routing off if you want to finish in the interactive router.
2. Open **Basic / Professional → Continue from Basic in a new folder**. The host requests a fresh worker job, checks numbered pin mapping, ERC errors and KiCad schematic parity, and asks for the parent directory. An unfinished PCB can have open nets or DRC findings. Review report.json. The job starts from default project settings. External project rules, custom net classes and other files from an imported project cannot be reconstructed from PCB text.
3. A new Studio-prefixed folder holds board.kicad_pro, board.kicad_sch, board.kicad_pcb, basic.pcbstudio, ERC, DRC and netlist files. Only these fixed names cross the staging boundary. A same-parent rename publishes the finished directory without replacing a prior project. An interrupted copy may leave a .partial folder. Treat it as incomplete.
4. In the bundled manager open Schematic Editor and PCB Editor. Save the schematic. Use **Tools → Update PCB from Schematic** (F8). Inspect component identity, removals, footprint changes and nets before applying. Save, refill zones and run project-specific ERC and DRC. Use the manager for symbol and footprint editors, the schematic simulator for compatible models, and PCB Editor’s 3D viewer for model-backed views. Only the three indicator models are included in the starter subset.
5. Close the editors and manager before returning to Basic. The native folder becomes the master. The original Basic session, reports and basic.pcbstudio are point-in-time copies. Explicitly import a saved board copy for Basic automation. Preserve a separate file for the result. Never replace a hierarchical project with a regenerated flat sheet.
6. Use **Back up and open a KiCad project** for existing .kicad_pro files. Choose only trusted projects in dedicated local directories. The host runs a recursive backup to %LOCALAPPDATA%\\PCB Studio\\Project backups before launch. It rejects nested links, detected *.lck files and projects above 2 GB. Backup covers the folder, including unrelated files there. External dependencies are excluded. Recover by extracting a completed ZIP into an empty directory and opening the restored project. Review and prune backups yourself.
7. **Gerber viewer** and **PCB calculator** launch the bundled native utilities. Load the actual plot and drill files in GerbView for inspection. Work from trusted local files.

## Safety boundaries

The host permits one native session, rejects worker requests during that session, holds a project lease and checks KiCad lock files. The host does not terminate editors on normal user close. Separate programs, network filesystems, detached GUI processes, operating-system shutdown and writers that ignore locks are outside this guarantee. Respect native lock warnings. Keep projects out of the install directory. The Studio backup is not a transactional filesystem snapshot. No automatic write-back or reverse merge is provided.

Native programs run with user permissions. Use a private account and trusted library, model and project directories. KiCad has a dedicated profile under local app data. The initial manager settings disable update and package polling. This does not establish zero network traffic from every bundled component. Confirm offline use independently. See [redistribution review](REDISTRIBUTION.md).

## Acceptance tests still needed

- On a clean Windows machine exercise both dashboard dialogs, save a hierarchy and a custom symbol and footprint, and reopen the project. Change a value and a connection, review F8 and confirm identifiers and existing placement survive. Exercise cancel, lock conflicts, unexpected editor exit and restore.
- Manually route a pair around an obstacle, tune skew, apply a scoped rule, change stack-up, refill a plane and check violations. Verify named part models in Alt+3, run the native simulator with a licensed active model, inspect plotted Gerber and drills and qualify the physical print.
- Verify preserved inventory and revisions across genuine user upgrades. Qualify optional model packs, offline first launch, update authentication and recovery. Complete license review before distributing anything.
- Basic features remain bounded by [the 65-row audit](KICAD_FEATURE_PARITY.md). Further work includes validated ESP32 and ESP32-S3 project templates, advanced placement constraints, true production panels and automatic signed updates. Do not infer completion from a library search or a window title.

## Module starts

Professional mode can create an ESP32-WROOM-32E or ESP32-S3-WROOM-1 project in a fresh folder. These are native editing exercises. Each uses the installed module symbol, its library footprint and antenna rule area on a 60 × 60 mm rectangle. The worker takes the pin nets from KiCad XML, including stacked ground pins, and requires zero schematic-parity findings. The original Basic project stays independent. Module starts contain DRAFT.txt in place of a Basic snapshot.

| Debian KiCad 9.0.2 draft | Pin numbers | ERC findings | DRC violations | Schematic parity findings |
| --- | ---: | ---: | ---: | ---: |
| ESP32-WROOM-32E | 39 | 36 | 15 | 0 |
| ESP32-S3-WROOM-1 | 41 | 42 | 15 | 0 |

Do not manufacture either draft. They intentionally omit the supporting circuitry. Read the exact module data sheet, check package revision, pad and drill capabilities, antenna clearance and overhang, exposed ground, strapping and programming. Resolve all electrical and design findings, including silkscreen edge and drill constraints. Never relax a rule solely to clear the report.

## Implementation record

- f350fa5 stages projects and separates working copies. 53db13b adds the desktop session, backup, mode dialog and distribution gate.
- f14bd85 adds the three 9.0.2 model files and an assembly test that reads the STEP product names and assembly references. It does not establish collision or enclosure fit.
- 2c00c98 and 7f0e227 initialize isolated profiles and caches after the runner found settings migration and opt-in dialogs. The new profile never creates the Sentry opt-in marker. Machine policy can override application defaults.
- 92de3ba adds module drafts, validates the existing installation includes the native executables and waits for canvas startup before closing test processes.

## Verification at 92de3ba

[Linux push](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52550980465) and [Linux pull request](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52550989428) passed. The local regression run passed 37 tests with 10 warnings, including SWIG deprecation. The UI build retains a chunk size warning. No claim of full parity follows from passing these fixtures.

### Reproduce the electrical handoff check

1. Use desktop/indicator.json as the sheet in a generate request, auto enabled, two layers. Send that sheet and the returned board to the professional worker action in an isolated local job folder. Copy the three board.kicad_* design files together to a new project directory. This run produced 10 tracks and zero open nets or DRC findings.
2. In the new project run `kicad-cli pcb drc --schematic-parity --format json -o report.json board.kicad_pcb`. Record the reference positions and each track’s layer, net and endpoints. Change the R1 Value property in the schematic from 470R to 510R. Rerun the command. This produced one schematic discrepancy while ordinary DRC and open-item counts stayed zero.
3. In the test copy load the PCB with pcbnew.LoadBoard, call FindFootprintByReference("R1").SetValue("510R") and save using pcbnew.SaveBoard. Reload, compare the recorded positions and track tuples, then repeat parity DRC and `kicad-cli sch erc --format json -o erc.json board.kicad_sch`. This restored zero findings and preserved all recorded coordinates. This test uses explicit value edits, separate from the unverified interactive F8 transaction.
4. Set KICAD9_3DMODEL_DIR to the absolute models directory. Render using `kicad-cli pcb render -w 960 -h 640 --rotate 40,0,20 -o proof.png board.kicad_pcb`. Export gerbers and drill into a clean plots directory. The run produced both copper sides, solder mask, silkscreen, board outline, Gerber job and Excellon data. Inspect the outputs independently before production.

![KiCad rendering of the routed indicator with the three STEP models](docs/native-indicator.png)

### Windows verification

[Windows x64 run 52550980427](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52550980427) passed at 92de3ba. The job used real production binaries on windows-2022. It tested private-path routing, PDF, a divider operating point, linked fabrication, STEP assembly references, PNG rendering and both ESP draft workers. The host exercised project staging, backup creation, a simulated lock, project-titled windows for the manager and both editors, utility window startup and clean shutdown. It launched the editors separately on a disposable test project. The production path launches the manager. The test does not establish interactive editing through the manager or visual fidelity of the entire tool suite.

Full installer, portable extraction, shortcut, negative upgrade target, reconstructed 0.2.0 migration on shared runtimes, recovered test board, unchanged index, removal and SHA-256 recomputation passed. User data on a consumer laptop, a genuine 0.3.0 installation, crash recovery, and signed updates still require qualification. No binary artifacts were uploaded. Production release remains blocked by the functional acceptance list and the [redistribution audit](https://github.com/RajputDhruv444/pcb-studio/blob/dev/pcb-studio-mvp/REDISTRIBUTION.md).
