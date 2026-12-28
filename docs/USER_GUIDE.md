# PCB Studio field guide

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
