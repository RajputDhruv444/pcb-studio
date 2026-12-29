# PCB Studio field guide

## From blank sheet to fabrication

![LED indicator drawn inside PCB Studio](sheet.png)

1. Save any existing work first. Open **Sheet → New sheet**. Click or drag **Header**, **R**, and **LED** from the palette. The example uses a regulated 5 V supply, 470 Ω resistor and a red LED. For the prewired version, use **LED template**. The example still requires polarity, current and bench checks.
2. Select a part to set its value or footprint. Drag the body to move it. Use R to rotate or use the side panel to mirror, duplicate or delete. Search uses installed symbols. Supply the exact footprint identifier if needed. A direct single-unit symbol with unique numbered pins must match the footprint. Verify every pin against the data sheet, especially pin 1.
3. Click the small connection circles in pairs. Connect J1.1 to R1.1, R1.2 to D1.2, then D1.1 to J1.2. Reuse a connected pin to branch. Crossed lines do not connect. Change labels with the numbered pin buttons. Changing one pin reassigns only that pin. To name the supply VCC or return GND, give all pins on that net the same name. Clearing a label opens the pin. Escape cancels a pending connection.
4. Check that there are zero open pins. Run **Check sheet · ERC**. KiCad exports a netlist for comparison with every pin before checking electrical rules. Resolve errors and review warnings. Use the schematic download for a KiCad schematic, PDF, ERC JSON, XML netlist and drawing data. Exported labels represent connectivity even where visual wire paths differ.
5. Set width and height in mm. Start with 55 × 40 and two layers. **Generate PCB replaces the working board.** Leave routing enabled for the automatic path. For manual adjustment, turn routing off, adjust the initial two-layer placement in Edit and choose the layer mode in Route. Keep a backup before regenerating. There is no incremental layout merge.
6. Inspect DRC, open items and actual track layers. Use **Save PCB** and **Sheet → Save project** after generation. A .pcbstudio file stores the sheet and current working board, which may have been edited independently. Inventory, routing settings, undo and revision history remain outside the file. Open copy reloads a saved project. Importing a trusted flat .kicad_sch makes a new drawing from connectivity. Positions, graphics, extra fields and original library versions are not preserved. Never overwrite the source.
7. Use **Print → Linked sheet + fabrication ZIP** to require a matching board, ERC and DRC. The older board-only Fabrication ZIP and exchange ZIP do not check against the active sheet. The separate exchange archive contains a board-only STEP body, IPC-2581 XML, ODB++ ZIP, front and back SVG and DRC JSON. Review with independent CAM tools. Use calibrated PDF for toner transfer. Confirm scale, all warnings, layer order, net assignments and fab-specific rules before ordering or etching.

## Library and board editing

Pick a project, or create a blank rectangular board. Select **Library** and search for NE555P, ESP32-C3 or ATtiny85-20P. The first 60 matches use part name, library, keywords, package, description and manufacturer text when present. Enter multiple terms to narrow matches. For example, search for ESP32 and QFN together. THT and SMD filter by the default footprint's pad definitions. A part without a default footprint needs an explicit assignment. Use the footprint browser to identify a library and part name. Enter the exact Library:Footprint identifier in the symbol view and choose Check assignment.

![KiCad search and pad preview](library.png)

The preview uses real pad centres and dimensions with simplified rectangular bounds. The pin list comes from the installed symbol including inherited pins. Before placing a part, compare each number, name, orientation and package variant with the manufacturer's drawing. Number sets can match even when two packages are electrically incompatible. A footprint-only part has no symbol guarantee. Surface mount, lead pitch and drill availability require separate DIY checks.

Choose Place on board, click the desired position, and enter a reference. Escape exits placement. Use Circuit for physical wiring and Edit for placement. The general library does not automatically create a simulation model or extend the curated schematic writer. See the [main guide](../README.md) for the orientation and assembly assumptions.

## Local revisions and purchases

Open Local revisions and save a named snapshot before routing or experimenting. Restore reopens the PCB through KiCad. The displayed deltas count components and track/via objects, without comparing geometry. Recovery uses a separate last-board slot. Save PCB is the portable backup. Revision storage belongs to the local browser or desktop profile.

The BOM tab groups by value and footprint name. Enter unit prices in one currency and stock quantities for your own records. The subtotal excludes unpriced groups and ignores taxes, shipping and purchase minimums. Alternative part text is personal data, not a validated substitute. Inspect the CSV before using it for purchasing.

## Signal lab

Choose Battery monitor under More examples. Open Lab, choose VIN as source and OUT as probe. GND is the reference. The virtual source is ideal. The example uses two 10 kΩ resistors and a 100 nF capacitor. At 5 V the unloaded DC output should be 2.5 V. Its pole is approximately 318.31 Hz from 1/(2π × 5 kΩ × 100 nF). Confirm source limits and ADC ratings independently. No battery protection is provided.

![Measured low-pass response in ngspice](lab.png)

- DC operating point displays probe voltage, current supplied and input power. DC sweep runs from zero to the selected source in 100 intervals.
- AC uses a unit-amplitude sinusoidal excitation, 40 samples per decade from 1 Hz to 1 MHz. The magnitude trace is 20 log10 of the voltage gain. CSV values are linear magnitude and degrees.
- Transient uses a 250 Hz pulse, 1 µs delay, 1 µs rise and fall, and 2 ms high time. Select the voltage or current trace. Move the sample slider to read coordinates.
- Only the curated ideal resistor, capacitor and inductor footprints and open two-pin headers are modeled. Use 10k, 470R, 100nF, 1uF or 2mH. Arbitrary model files, SPICE text, active devices and parasitics are unsupported. Simulating a netlist ignores PCB routing status.

## Manufacturing and DIY

Use Inspect to resolve opens, shorts, clearance and outline errors before downloading a fabrication package. Review the actual board in KiCad. Standalone checks do not include the original project's custom rules. Select Print for the ZIP or a standalone PDF. Proofs remain available for incomplete layouts. Negative uses KiCad's negative plot option on copper and silk. The drill template uses positive polarity only.

Use matching scale and registration marks on both faces. Print a proof at **100% Actual Size**, measure the 50 mm reference, and compare two adjacent pads against a real connector. Verify pin 1 after any mirror operation. Do not use the rectangular drill template as a milling path. Paper copies are separate proofs. There is no routed panel frame or automated etching allowance. Double-sided vias need manual connections. Multilayer boards require professional fabrication.
