# PCB Studio 0.3.0 preview compared with KiCad 9.0.2

PCB Studio covers one small, flat, schematic-first workflow. Full KiCad parity remains open. This audit counts functions exposed inside PCB Studio. Shipping a KiCad executable or retaining an object in a board file does not establish editor support.

## Baseline and interpretation

The baseline is the KiCad Team’s English manuals shipped in [kicad-doc-en 9.0.2+dfsg-1](https://deb.debian.org/debian/pool/main/k/kicad/kicad-doc-en_9.0.2+dfsg-1_all.deb). Section links below point to the corresponding official 9.0 online manuals, which can receive corrections. Debian checks require CLI 9.0.2. The Windows build pins upstream 9.0.2 and Freerouting 2.6.0. The worker uses KiCad CLI for checks and exports, KiCad 9’s deprecated pcbnew Python bindings for board operations, native Freerouting for automatic routing and ngspice for simulation. No desktop KiCad session is required for the supported path. Migration off SWIG needs a separate compatibility test before upgrading KiCad.

**Implemented and verified** means a repeatable test exercised the named subset. **Partially implemented** identifies missing parts of a larger workflow. **Experimental** identifies outputs needing more validation. **Unsupported** means no usable workflow. **Planned** identifies an intended extension without a working implementation. Test evidence is scoped to fixtures and platforms in [the checkpoint](CHECKPOINT.md). An export test cannot qualify a factory, printer, component, circuit or external importer.

## Projects and capture

| Capability and KiCad reference | Status | Studio workflow, evidence and limitations |
| --- | --- | --- |
| [Project creation, save and reopen](https://docs.kicad.org/9.0/en/kicad/kicad.html#_using_the_kicad_project_manager) | Partially implemented | Sheet saves a versioned .pcbstudio drawing plus working board. Local revisions store boards only. No multi-file project database, path remapping or complete .kicad_pro import. |
| [Archive and restore](https://docs.kicad.org/9.0/en/kicad/kicad.html#project-archive) | Partially implemented | Linked fabrication ZIP contains a board, sheet, generated project defaults and reports. Keep original rules and libraries separately. No native archive restore. |
| [Templates](https://docs.kicad.org/9.0/en/kicad/kicad.html#project-templates) | Partially implemented | Editable LED sheet and several board examples. No KiCad template directory or parameterized project wizard. |
| [Version control](https://docs.kicad.org/9.0/en/kicad/kicad.html#_git_integration) | Unsupported | Local browser revisions have object-count deltas. No Git operations or conflict resolution. |
| [Output jobsets](https://docs.kicad.org/9.0/en/kicad/kicad.html#jobsets) | Unsupported | Print runs fixed worker operations. No job definition editor or runner. |
| [Blank flat sheet and component insertion](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#schematic-creation-and-editing) | Implemented and verified | tests/capture.mjs places a header, resistor and LED from scratch and reopens their project. One sheet with at most 25 parts. |
| [Graphical editing](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#schematic-creation-and-editing) | Partially implemented | Drag, rotate, mirror, duplicate, delete, edit value, undo and redo. Simplified bodies and automatic wire paths. No drawing tools, buses or graphical equivalence. |
| [Electrical pin graph](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#electrical-connections) | Implemented and verified | Click two pin circles. KiCad independently exports XML and the worker compares every pin and net. tests/test_sheet.py exercises rotated and mirrored components. |
| [Junctions, labels and branches](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#electrical-connections) | Partially implemented | Reuse a pin or net name to branch. Crossings are unconnected. Export uses global labels at pins. No free junctions, bus aliases or draggable wire vertices. |
| [Power and ground](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#power-symbols) | Partially implemented | GND and VCC are net names. No graphical power symbols, power flags or supply inference. Review undriven inputs. |
| [Annotation](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#reference-designators-and-symbol-annotation) | Partially implemented | New parts receive references. Duplicate references are rejected. No batch reannotation by sheet, unit or location. |
| [Hierarchy, sheet pins and repeated sheets](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#hierarchical-schematics) | Unsupported | Import rejects sheets. No flattening, hierarchy navigator or sheet-local scope. |
| [Reusable schematic design blocks](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#schematic-design-blocks) | Planned | LED template is app-specific. Native block libraries, insertion and metadata are pending. |
| [Assembly variants and exclusions](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#bom-export) | Unsupported | The 9.0 documentation describes BOM fields, exclusions and DNP. No general variant manager assumed for this baseline. Studio does not maintain per-variant fit lists. |
| [Schematic, PDF and XML export](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#netlist-export) | Implemented and verified | Sheet writes .kicad_sch with embedded symbol definitions and runs CLI netlist, PDF and ERC. The test reimports the generated connectivity. |
| [External KiCad schematic import](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#schematic-creation-and-editing) | Experimental | Open copy reconstructs a supported electrical graph from CLI XML and installed parts. Layout, other fields and artwork can be lost. Retain the original. No in-place round trip. |
| [Forward generation](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#schematic-to-pcb) | Implemented and verified | Generate PCB assigns pads, places parts and optionally routes. Tests check KiCad schematic parity and reject a stale linked package. |
| [Incremental synchronization and cross-probing](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#forward-and-back-annotation) | Planned | Generation replaces the board. No ECO preview, layout-preserving diff, reverse changes or linked selection. Save a separate copy first. |

## Symbols, footprints and libraries

| Capability and KiCad reference | Status | Studio workflow, evidence and limitations |
| --- | --- | --- |
| [Library browsing](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#symbols-and-symbol-libraries) | Partially implemented | Library searches local indexed records with package and mount filters. tests/test_app.py checks NE555P. Indexed records have no blanket pinout guarantee. |
| [Footprint association](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#assigning-footprints) | Partially implemented | Installed defaults or explicit Library:Name. Compare numbered pin and pad sets, then verify polarity, pitch and pin function manually. No bulk assignment rules. |
| [Symbol editor](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#creating-and-editing-symbols) | Planned | Instance values and footprints are editable. Creating library graphics, pins, aliases and electrical types remains open. |
| [Units and body styles](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#symbol-units-and-body-styles) | Unsupported | Sheet requires direct definitions with unique numeric pins and matching pads. Search results may include unsupported derived or multi-unit symbols. |
| [Footprint editor](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#creating-and-editing-footprints) | Planned | Board instance edits only. No pad geometry authoring, courtyard creation, footprint wizard or library write-back. |
| [Custom pad primitives and apertures](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#custom-pad-shapes) | Unsupported | Preview bounds simplify shapes. No polygon pad construction or paste/mask aperture editor. |
| [Database and shared libraries](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#database-libraries) | Unsupported | SQLite is a local search index. No KiCad database library configuration, remote synchronization or personal pack management. |
| [Plugin and content manager](https://docs.kicad.org/9.0/en/kicad/kicad.html#plugin-content-manager) | Unsupported | No plugin installation, execution or update channel. |

## Layout, constraints and routing

| Capability and KiCad reference | Status | Studio workflow, evidence and limitations |
| --- | --- | --- |
| [Board outline and geometry](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#board-setup-stackup) | Partially implemented | Create rectangles 10–300 mm wide by 10–250 mm high. Read existing board bounds. No precise outline, cutout or bend editor. |
| [Component editing and placement](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#_aligning_objects) | Partially implemented | Select, move, rotate, lock and change values. Automatic placement uses connectivity, rectangular bounds, visible silkscreen and a connector edge preference. No general keepout-aware optimizer, group or thermal analysis. |
| [Layer display](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#_layer_controls) | Partially implemented | Copper visibility, pan, zoom, grid, selection and measurements. Simplified SVG and zone bounds. No high-contrast layer presets or exact shape rendering. |
| [Interactive routing](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#routing-tracks) | Partially implemented | Chain straight segments on the chosen net and side, then check the result. No live obstacle avoidance or interactive via transitions. |
| [Push and shove and walk-around](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#interactive-router-settings) | Unsupported | No collision-aware interactive router. DRC runs after edits. |
| [Differential pair routing](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#routing-differential-pairs) | Unsupported | No paired cursor, coupled gap control or pair validation. |
| [Length and skew tuning](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#length-tuning) | Unsupported | No meanders, delay targets, skew matching or tuning reports. |
| [Net analysis](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#net-inspector) | Partially implemented | Inspect connectivity, track counts and open nets. No full length, delay or via contribution report. |
| [Widths, gaps and classes](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#board-setup-net-classes) | Partially implemented | Route applies default-class width, clearance and through-via dimensions. No multiple class assignments, pair rules or guarantee of preserving external project settings. |
| [Custom rules](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#custom-design-rules) | Unsupported | No .kicad_dru editor or project rule import. Standalone defaults cannot certify customer rules. |
| [Constraint debugging](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#clearance-and-constraint-resolution) | Unsupported | No rule-resolution inspector or override explorer. |
| [Through vias](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#placing-vias) | Implemented and verified | Manual via test and router path use genuine pcbnew objects. Check annular ring and drill against fabricator limits. |
| [Advanced vias and padstacks](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-and-via-properties) | Unsupported | No layer-specific padstack editor, microvia, blind or buried via creation. Reading a width on one layer cannot verify the stack. |
| [Multilayer stack-up](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#board-setup-stackup) | Partially implemented | Choose 2, 4, 6 or 8 copper layers for routing. Front-only uses a two-layer container. No dielectric stack editor, material library or controlled impedance solver. |
| [Copper zones](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#working-with-zones) | Partially implemented | Rectangular plane creation and refill. No arbitrary contours, cutout, priority and thermal controls or exact filled-area rendering. |
| [Keepouts](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#pcb-rule-areas) | Partially implemented | Basic rectangular restrictions. No condition editor. Validate the result separately after routing and filling. |
| [Local full-board autorouting](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#_specctra_dsn_exporter) | Implemented and verified | PCB Studio adds Freerouting through KiCad DSN and SES. tests/test_app.py covers 1/2/4/6/8 modes on a small bridge and front-only THT. Existing traces are checked. Layer count does not prove dense inner-layer use or completion on every board. |
| [Arrays and productivity](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#creating-arrays) | Partially implemented | Sheet duplication, history, keyboard shortcuts and local revisions. No layout arrays, bulk properties, geometric diffs or advanced alignment. |
| [Repeated channel placement](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#multichannel) | Unsupported | No channel replication or hierarchy-aware layout. |

## Checks, simulation and visualization

| Capability and KiCad reference | Status | Studio workflow, evidence and limitations |
| --- | --- | --- |
| [ERC](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#erc) | Implemented and verified | Check sheet runs CLI ERC after netlist comparison. Generation rejects errors. Inspect individual warnings and exported JSON. No configurable pin conflict map. |
| [DRC and schematic parity](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#design-rule-checking) | Implemented and verified | CLI JSON provides violations and unconnected items. Generated boards and linked packages also run schematic parity. Ordinary board inspection lacks linked-project rules. Fixture includes stale value rejection. |
| [SPICE analysis](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#simulator) | Partially implemented | Lab uses native ngspice for supported passive networks with one ideal source and GND. Operating point, DC sweep, transient and AC tested on Debian. No noise, distortion or Monte Carlo UI. |
| [SPICE models](https://docs.kicad.org/9.0/en/eeschema/eeschema.html#simulation-model-editor) | Unsupported | No model editor, arbitrary directives, external subcircuits or automatic active-device models. Unsupported parts are rejected. |
| [3D visualization](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#threed-viewer) | Experimental | Three.js provides orbit and simplified bodies. No model-backed interference, accurate enclosure checks or ray tracing. |
| [Footprint model assignment](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#footprint-3d-models) | Planned | Model packs and transforms remain open. No arbitrary model file resolution. |
| [Mechanical STEP export](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_step_export) | Implemented and verified | Print exports board-only STEP via KiCad. Test checks STEP envelope. No component solids or dimensional interchange qualification. |
| [Other mechanical formats](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#_3d-export) | Unsupported | No UI for VRML, IDF, BREP, GLB, STL or XAO. |
| [Engineering calculators](https://docs.kicad.org/9.0/en/pcb_calculator/pcb_calculator.html#transline) | Partially implemented | Calc covers Ohm, divider, LED, RC, copper loss, via diameter, IPC-2221 current and simple temperature rise. No transmission-line, field or thermal solver. |

## Manufacturing and interchange

| Capability and KiCad reference | Status | Studio workflow, evidence and limitations |
| --- | --- | --- |
| [Gerber and drill inspection](https://docs.kicad.org/9.0/en/gerbview/gerbview.html#_layers_manager) | Planned | No GerbView file viewer, aperture highlighting or layer overlay. Inspect actual manufacturing files independently. |
| [Gerber plots](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_gerber_export_one_layer_per_file) | Implemented and verified | KiCad plots are included in the small-board package tests. No CAM importer or Gerber-to-board reconstruction. |
| [Excellon](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_drill_file_export) | Implemented and verified | KiCad drill output for drilled fixtures. Check plated and non-plated tools with the fabricator. |
| [Assembly coordinates and BOM](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_position_file_export) | Partially implemented | CSV positions in mm and per-footprint BOM. BOM tab adds manual pricing and stock. No vendor-specific rotation normalization, procurement validation or assembly variant handling. |
| [IPC-2581](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_ipc_2581_export) | Implemented and verified | Print creates design.xml. Test checks the root element and exchange ZIP. No independent schema or factory acceptance test. |
| [ODB++](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_odb_export) | Implemented and verified | Print creates design.zip. Worker checks archive CRC and step entries. No CAM comparison. |
| [Copper SVG](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_svg_export) | Implemented and verified | Front and back copper SVG parsed as XML. Use calibrated PDF for transfer. No verified SVG printer scale. |
| [Homemade fabrication](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_pdf_export) | Implemented and verified | Studio adds mirrored, negative, drill, alignment and scale proofs. Digital PDF tests cover pitch and polarity. Measure a printed ruler before use. No physical process guarantee. |
| [Production panelization](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#_generating_outputs) | Unsupported | Repeated printed images are proofs only. No break tabs, V-scores, compensated etch paths or isolation milling. |
| [External project interchange](https://docs.kicad.org/9.0/en/kicad/kicad.html#_importing_a_project_from_another_eda_tool) | Unsupported | No Altium, Eagle or other project converters exposed. CLI availability alone confers no support. |
| [Native PCB interchange](https://docs.kicad.org/9.0/en/cli/cli.html#_pcb_commands) | Partially implemented | Import trusted KiCad 9 boards and save edited copies. Missing project settings, complex objects and versions outside the pin need independent checking. |
