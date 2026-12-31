# 0.3.0 advanced preview checkpoint

**Current [development report and upgrade guidance](DELIVERY.md).** Distribution is on hold. Older preview downloads do not contain this work.

**Native integration in progress.** See the [current checkpoint](NATIVE_INTEGRATION.md) and [distribution review](REDISTRIBUTION.md). The 0.3.0 instructions and downloads below refer to the earlier preview. This branch has no approved 1.0 installer.

The baseline is fb0e074 on dev/pcb-studio-mvp. [PR 1](https://github.com/RajputDhruv444/pcb-studio/pull/1) remains a draft against main. The agreed migration baseline is 0.2.0. The laptop version is unconfirmed. The current preview needs separate laptop acceptance. See the [65-row parity matrix](KICAD_FEATURE_PARITY.md), [workflow](docs/USER_GUIDE.md) and [Windows migration guide](WINDOWS.md).

## Delivered in this iteration

- 11a27ee adds graphical flat capture, library-backed pin resolution, project save/reopen, a wired LED template, KiCad schematic and netlist generation, ERC, connected placement, optional routing and linked package checks. The placement bounds include visible text. Connectors favor the left edge.
- 4639fee adds KiCad board-only STEP, IPC-2581, ODB++ and copper SVG with structural checks. The exchange archive uses board DRC. For linked verification choose the separate linked archive.
- 56242d3 adds the manual Windows update installer, recovery and baseline checks, component reuse, optional public release information, WebView2 prerequisite handling and separate downloads.
- 038c9af compares supported workflows with the official KiCad 9.0.2 manuals. f3ea4f9 initializes the bundled library tables and adds CLI stage diagnostics.

## Evidence and boundaries

- The TypeScript and Vite build passed. The lazy Three.js bundle produces a size warning. The Debian regression suite passed 35 tests with 10 deprecation warnings, including pcbnew SWIG. Five focused schematic and PDF checks passed again after the CLI path changes.
- Chromium passed tests/browser.mjs and tests/capture.mjs. The capture test wires J1, R1 and D1 from blank, runs ERC, saves and reopens the drawing, generates a routed board and checks zero findings. The worker fixture checks schematic parity, mirrored and rotated pins, manufacturing files and rejection of a changed value. Numeric checks cover exact PDF pitch digitally. Hardware, physical print scale and board-house acceptance remain untested.
- Initial [Windows integration run](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52543390575) passed routing modes, PDF and an ngspice divider before failing at schematic generation. The Linux push and PR checks passed at that checkpoint.

## Remaining work in priority order

1. Improve schematic editing with native power symbols, explicit junctions, faithful symbol geometry, hierarchy and guarded incremental updates. Verify reference and pin changes with preserved placement and tracks. Add cross-selection and conflict handling.
2. Extend placement constraints, functional grouping and decoupling. Add custom part editors, outline tools and library version management. Check dense layout cases with independently inspected copper and clearance.
3. Reuse suitable KiCad routing functionality for interactive obstacles, pairs, custom rules, via stacks and tuning. Extend SPICE only with validated models. Maintain the 9.0.2 pin until a supported headless replacement for the deprecated SWIG calls is verified.
4. Qualify model-backed 3D and mechanical interchange, CAM inspection, panels, CNC and additional calibrated DIY outputs. Validate new calculators against reference examples. Test template circuits individually. SiliconLab awaits a verified device mapping and equivalence tests.
5. Verify the installed app offline on a clean consumer Windows machine. Exercise stock, settings and revision recovery with a backed-up user profile. No release-signing trust anchor is configured. Keep updates manual until signed metadata, authenticated staging, interruption, rollback and malicious-package tests pass. Audit exact transitive licenses and corresponding source availability before release. Retain upstream archives and notices alongside any distributed binaries.

## Windows worker follow-up

The [next Windows attempt](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52544015278) timed out in generation. A local reduction isolated KiCad 9.0.2 Specctra assertions to three decorative footprint arcs. a5bbd66 represents only front/back fabrication and silkscreen arcs as chords during DSN export and restores them in a finally block. A direct comparison confirmed all three original arc endpoints, midpoints and layers. Both focused routing tests passed. The [Windows worker](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311) then passed the isolated-PATH tests including genuine generation, routing and linked packaging.

## Review builds for a5bbd66

[Windows x64](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311), [Linux push](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044463) and [Linux PR](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545055304) passed. The Windows job tested native startup, portable startup, rejection on an empty target, full installation, shortcuts, a rebuilt 0.2.0 host/UI/worker over shared runtimes, manual overlay, file hashes, unchanged library index, recovery of the test board and uninstall. This fixture used the verification profile. It did not upgrade a real laptop or validate every user setting, a missing WebView2 installation, network isolation, release metadata or interrupted upgrades.

Sign in to GitHub and extract the outer Actions archive. These temporary unsigned downloads expire January 12, 2027. Sizes are decimal MB.

| Artifact | MB |
| --- | ---: |
| [Manual update for matching installations](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18155412018) | 58.4 |
| [Full installer](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18155047921) | 341.7 |
| [Portable](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18154494492) | 418.3 |
| [Checksums and notices](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18155207609) | 0.27 |
| [App source](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18155207586) | 0.63 |
| [KiCad and Freerouting source archives](https://github.com/RajputDhruv444/pcb-studio/actions/runs/52545044311/artifacts/18154324891) | 1206.4 |
