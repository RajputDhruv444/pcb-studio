# Architecture

React and TypeScript render a board projection in SVG. Three.js loads on demand for orbit, pan, zoom and opposite-side viewing. Component blocks are placeholders. The substrate uses board thickness but rectangular bounds, including edge stroke. The display omits some silk, graphics and inner copper. Zone boxes show extents only. Vite emits static assets served by FastAPI.

The canonical editable document is KiCad PCB text. The browser stores one recovery slot and up to 15 recent revisions in memory. The recovery slot omits history, view state and routing parameters. POST /api accepts JSON with board text, an action and action-specific fields. app.py isolates each request in a temporary working directory. engine.py uses Debian Python and KiCad 9 pcbnew. KiCad CLI runs standalone DRC with JSON coordinates in mm. No original project or custom rule files accompany imports. Inspection preserves the text. Editing reserializes through KiCad and refuses several complex object types. Work on copies. Unsupported constructs and older formats are not guaranteed lossless.

## Placement and routing

- design.py places unlocked parts on a 2 mm search grid. It orders parts by connectivity to fixed neighbors, scores positions by Manhattan distance and rejects footprint box overlaps with a 1 mm margin. It handles simple rectangular boards only. Automatic routing is a separate action after placement.
- The router uses KiCad ExportSpecctraDSN, native CLI Freerouting 2.6.0 and ImportSpecctraSES. Default-class width, clearance and through-via dimensions are set before export. They are routing inputs, not persistent custom DRC rules. Existing track endpoints, width, layer and net are checked after import. This conservative check can reject equivalent rerouting. Review the saved copy for other differences.
- Single-sided adds a full-board B.Cu keepout to DSN and rejects sessions with vias or back traces. Physical through pads can remain on both faces. Stack expansion requires an unrouted two-layer board without zones. Layer-count tests establish file exchange and connectivity for a small fixture, not routing density or use of every layer. No blind/buried vias, differential pair control, impedance calculation, per-layer direction, power allocation or custom stack materials. Autorouting with zones or rule areas is blocked. The UI shows activity and supports cancellation, without percentage reporting.
- schematic.py takes the installed KiCad 9 symbol definitions, reconstructs labeled two-pin circuits, runs a CLI netlist export and compares every reference, pin and net against the PCB before running ERC. The generated schematic uses new identifiers. This is a reconstruction, not synchronization of a user's existing schematic.
- art.py composites original KiCad monochrome vector plots with translation and optional horizontal reflection at unit scale. ReportLab supplies page furniture. The manual drill template approximates round holes and uses rectangular bounds. Inspect slots and nonrectangular outlines in KiCad. No panelization for fabrication is inferred from paper copies.
- manufacture.py blocks missing assignments, open connections and DRC errors. For eligible symbol sets it checks ERC errors too. Other boards receive no schematic or ERC. Review reports and untrusted CSVs before use.

## Calculator assumptions

V is volts, I amperes, R ohms. Ohm current = V/R1. LED resistance = (V − Vf)/I. Round up to a standard value and check I²R dissipation. Unloaded divider = V R2/(R1 + R2). Copper resistance at 20 °C = 0.01724 L/(w t) for length and width in mm and foil thickness in µm. Drop = IR. Legacy external IPC-2221 estimate = 0.048 ΔT^0.44 A^0.725 amperes for rise in °C and trace cross-section A in square mils. No ambient, cooling, plane or transient model. Verify thermals independently. Via pad diameter = drill + twice radial ring in mm, before plating and tolerance allowances.

## Desktop and library data paths

```mermaid
flowchart LR
    A[WinForms and WebView2] -->|origin-checked JSON message| B[Per-job KiCad Python]
    D[Browser developer mode] -->|loopback only| F[FastAPI]
    F --> B
    B --> K[pcbnew and KiCad CLI]
    B --> R[Freerouting native CLI]
    B --> S[ngspice shared library]
    B --> L[Read-only SQLite catalogue]
```

The desktop maps a fixed virtual HTTPS host to the compiled UI, disallows external navigations and handles only messages from its exact index URL. The desktop embeds no HTTP listener. A fresh KiCad Python process receives a job in a temporary directory, with a 120-second host timeout. Only the Linux developer worker applies POSIX resource limits. Per-user revisions are IndexedDB objects keyed by timestamp. Stock and favorites use local storage. Treat local storage as a convenience cache and save independent PCB files.

The index builder reads trusted installed KiCad 9 library trees at setup. Search returns bounded SQL results using parameterized values. Pin extraction depends on KiCad 9 library formatting and follows local symbol inheritance. Footprint resolution requires an indexed installation entry. Loading uses pcbnew. Matching pad numbers are necessary but insufficient. Resolve ambiguous mappings manually.

Additional calculator formulas use series R1+R2, parallel R1 R2/(R1+R2), resistor power V²/R1, stored energy CV²/2, time constant R1 C and estimated steady rise θP for user-supplied thermal resistance in K/W. No thermal coupling or PCB boundary model is included.

## Schematic-first workflow

Sheet.tsx maintains a separate flat drawing in studio.sheet.v1. The native version-1 document pairs it with a snapshot of the working board. sheet.py resolves installed definitions and pads, writes a KiCad schematic and validates its electrical graph through CLI XML. Generation uses stable symbol paths, real footprints and the existing placement and routing pipeline. Changes on one side do not update the other side. Only the linked package requires parity with the current drawing. Print also provides a separate KiCad exchange archive with structural integrity checks.
