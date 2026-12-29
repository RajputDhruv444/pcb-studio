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
