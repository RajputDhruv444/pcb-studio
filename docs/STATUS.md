# Engineering status · 0.3.0 preview

**Current [development report and upgrade guidance](../DELIVERY.md).** Distribution is on hold. Older preview downloads do not contain this work.

See the [detailed KiCad comparison](../KICAD_FEATURE_PARITY.md) and [test checkpoint](../CHECKPOINT.md).

The test suite uses actual boards. A passing fixture establishes the tested case only. Consult the exact commit and the Windows x64 job before relying on a binary.

| Area | Status | Evidence or boundary |
| --- | --- | --- |
| Sheet | Partially implemented | Blank flat capture, editable LED, XML and ERC checks, project reload, PCB generation and parity. No hierarchy, full graphics round trip or incremental ECO. |
| Exchange | Implemented and verified | STEP board body, IPC-2581 root, ODB++ steps and SVG structure on the routed LED. No external importer qualification. |
| Manual upgrades | Partially implemented | Version display, on-demand public metadata check and matching-engine installer. No signing key, automatic install or rollback. |
| Board import and inspection | Implemented and verified | KiCad 9.0.2 pcbnew, standalone CLI DRC, coordinates, unconnected items and clearance tests |
| Library | Implemented and verified | Debian index contains 36,741 combined symbol and footprint records. NE555P search, package mismatch, eight-pad placement and pin functions tested. This is not a count of validated parts. |
| Manual design and routing | Implemented and verified | Board creation, physical wiring, rectangular placement, locks, manual tracks and vias, refill and keepout tests |
| Autorouting | Implemented and verified | Native Freerouting 2.6.0 and actual KiCad DSN/SES. One front-only, two, four, six and eight layer options. Front-only also tested on a through-hole indicator. Verify DRC after each route. |
| Schematic reconstruction | Experimental | Curated two-pin devices, generated netlist comparison and KiCad ERC. No arbitrary schematic round-trip or hierarchical sheet editing. |
| Simulation | Implemented and verified | ngspice 44.2 tested against a divider with shunt capacitance for op, DC sweep, AC and transient. Linear passives only. Windows CI also checked the divider operating point. |
| DIY | Implemented and verified | Normal, negative, mirrored, pitch, drill and scale tests. No physical printer or etch qualification. |
| Manufacturing | Implemented and verified | KiCad board, limited schematic, default settings, drill, copper Gerbers, positions, BOM, DRC report and proof sheets. No process qualification. |
| Revisions and BOM | Implemented and verified | Save and restore a PCB, group materials and calculate a priced subtotal. Stock is manual. |
| 3D | Experimental | Geometric proxies, top and bottom, orbit. No physical models, height or collision validation. |
| Native desktop | Partially implemented | Windows x64 workflow compiles a self-contained .NET host. See Windows job for exact installer checks. Requires system WebView2. Hosted runner is not a clean consumer machine. |
| Advanced routing | Unsupported | Push and shove, differential pairs, length matching, blind or buried vias, impedance and custom stack rules. |
| Additional tools | Planned | Custom symbol and footprint editing, personal library packs, 3D models, custom outlines, real panelization, PNG proofs, Gerber inspection, project history comparisons beyond counts, plugin isolation. |

## Optional SiliconLab integration

The inspected SiliconLab documentation describes Icarus Verilog, VCD, simulation JSON and truth tables. None establish device selection, power pins or physical constraints. Yosys was unavailable on the development image. PCB Studio performs no HDL conversion. Integration would need a supported synthesis target, an explicit mapping to verified parts and equivalence tests.
