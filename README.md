# PCB Studio

**Current [development report and upgrade guidance](DELIVERY.md).** Distribution is on hold. Older preview downloads do not contain this work.

**Native integration in progress.** See the [current checkpoint](NATIVE_INTEGRATION.md) and [distribution review](REDISTRIBUTION.md). The 0.3.0 instructions and downloads below refer to the earlier preview. This branch has no approved 1.0 installer.

A local PCB workbench for small KiCad 9 designs. **0.3.0 engineering preview.** Use copies of trusted files and check the result in KiCad before building hardware.

![PCB Studio inspecting the routed indicator in Chromium](docs/workspace.png)

## Windows desktop

See [installation and troubleshooting](WINDOWS.md) for the native Windows x64 review build. The desktop uses private WebView2 messages and bundled engineering workers. No terminal or localhost URL is required. Read the [user guide](docs/USER_GUIDE.md) and [feature status](docs/STATUS.md) before fabrication.

## Developer server

See [developer setup](WINDOWS.md) for prerequisites. On Debian 13 x86-64 with the same prerequisites, run these commands from the checkout.

```sh
bash scripts/setup.sh
bash scripts/start.sh
```

Open http://127.0.0.1:8766 in a local browser. No account, Docker or external design service is required. The server serves the production build. Rebuild with `npm run build` after editing the frontend.

## Start from a blank schematic

Follow the [illustrated capture guide](docs/USER_GUIDE.md) for a three-part circuit. Start in **Sheet**, wire real pins, run ERC, generate and route, then use **Print → Linked sheet + fabrication ZIP** for the schematic parity check. Save before generation. This single-sheet workflow has no incremental synchronization. See the [KiCad 9.0.2 comparison](KICAD_FEATURE_PARITY.md) and [verification checkpoint](CHECKPOINT.md).

## Try a complete board

1. Select **LED indicator**. J1 pin 1 takes regulated +5 V and pin 2 is return. R1 is 470 Ω. D1 pin 2 is the anode and pin 1 the cathode. A 2 V red LED would draw about 6.4 mA and dissipate about 13 mW. Verify actual polarity, forward voltage, resistor rating and connector orientation. This example has not been bench tested.
2. Open **Circuit** to inspect labels or export the schematic ZIP. Check the ERC JSON inside. Select **Route**, keep two layers and press **Route board**. To try front-only copper, reopen the original before changing the layer count. The one-net **Signal bridge** is the minimal 1/2/4/6/8-layer routing fixture.
3. Inspect open connections, trace layers and DRC. Dashed lines are missing connections. Select components by their pads or list entry. Drag to pan and use the wheel to zoom. Download the report for full KiCad messages. Save PCB downloads an editable board.
4. In **Print**, choose copper, drill template or front silk. Print at **Actual Size / 100%** with scaling disabled. Measure the 50 mm ruler and compare hole spacing to the part. Test orientation against pin 1. Mirroring flips horizontally and depends on your transfer process. Use the corner crosses to align two sheets. Make a proof and check both faces before etching.
5. Use **Fabrication ZIP** for KiCad Gerbers, Excellon output where holes exist, positions, BOM, board, default project template, inspection report, metadata and proof PDFs. Curated compatible boards also include a generated schematic, XML netlist and ERC. Check every warning. The template carries default settings and cannot restore an imported project's rules. Reconcile footprints and schematic identifiers in a copy before updating a PCB from a schematic.

## Draw your own

- Create a blank rectangle. Choose **Edit → add**, a footprint and a canvas location. Enter a unique reference. Select parts before moving, rotating, locking or editing values. Automatic placement uses rectangular boundaries, footprint bounds and connected neighbors. Leave tracks and zones until placement is done.
- In **Circuit**, click two pins to wire them. Click a numbered pin in the side panel to assign a label. Reuse labels for junctions, VCC and GND. Configure physical pin numbers from the actual datasheet. The block diagram has no inferred IC functions. The editable schematic writer supports up to 25 fully assigned curated resistor, capacitor, inductor, diode, LED and two-pin header footprints. It infers symbols by footprint and checks KiCad's exported pin connectivity. Confirm symbol suitability manually.
- In **Edit**, pick the trace net and side, then click successive points. Escape ends a chain. Match grid pitch to pad positions. Click once for a through via, or twice to measure or define a plane or keepout rectangle. Use the existing ground net for a plane. Add zones after autorouting. Ctrl+Z and Ctrl+Shift+Z traverse the in-memory history. The last successful PCB is cached in browser storage. Save separate files for durable versions.
- For offline headless work, run `source scripts/activate` first. See [architecture and limitations](ARCHITECTURE.md), [tests](CONTRIBUTING.md), [security](SECURITY.md) and [licenses](THIRD_PARTY.md).

## Scope and roadmap

The SVG and 3D views simplify outlines, pads, arcs, holes, zones and bodies. Use KiCad for exact geometry. The board-only DRC uses standalone defaults. Passing checks cannot guarantee electrical correctness or manufacturability. DIY single-sided mode routes **front** traces only inside KiCad's two-layer container. Inspect other graphics, pads and copper before printing. Use insulated jumpers for unresolved connections. Home double-sided boards need manual plating or soldered connections. Avoid home multilayer fabrication.

Next work includes manufacturing rule profiles, custom outline editing, richer symbols and electrical checks, dense routing fixtures, component models and clean-machine Windows qualification. See [the additional routing-tested examples](examples/README.md) for pinouts, assumptions and hardware checks still needed.
