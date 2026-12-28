from design import blank, add, p

b = blank(dict(w=45, h=30))
add(b, "Header", "J1", "5V", 26, 34, {"1": "VCC", "2": "GND"})
add(b, "Resistor", "R1", "470R", 36, 29, {"1": "VCC", "2": "LED_A"})
add(b, "LED", "D1", "Red", 52, 37, {"1": "GND", "2": "LED_A"})
assert p.SaveBoard("examples/indicator.kicad_pcb", b)


# Pin order follows installed KiCad 9 symbols. Headers are our own interfaces.
def component(kind, ref, value, x, y, pins):
    add(b, kind, ref, value, x, y, {str(n): v for n, v in enumerate(pins.split(), 1)})


def finish(name):
    if not p.SaveBoard("examples/" + name + ".kicad_pcb", b):
        raise RuntimeError(name)


b = blank(dict(w=80, h=55))
component("Header", "J1", "5V", 26, 45, "VCC GND")
component("DIP8", "U1", "NE555P", 55, 43, "GND TIME OUT VCC CTRL TIME DIS VCC")
component("Resistor", "R1", "10k", 70, 30, "VCC DIS")
component("Resistor", "R2", "68k", 72, 41, "DIS TIME")
component("Resistor", "R3", "680R", 35, 53, "OUT LED_A")
component("Capacitor", "C1", "10uF", 76, 54, "TIME GND")
component("Capacitor", "C2", "10nF", 58, 61, "CTRL GND")
component("Capacitor", "C3", "100nF", 57, 36, "GND VCC")
component("LED", "D1", "Red", 38, 63, "GND LED_A")
finish("flasher")

b = blank(dict(w=56, h=34))
component("Header", "J1", "9V", 25, 35, "VIN GND")
component("TO220", "U1", "L7805", 45, 34, "VIN GND VOUT")
component("Capacitor", "C1", "330nF", 35, 40, "VIN GND")
component("Capacitor", "C2", "100nF", 55, 40, "GND VOUT")
component("Header", "J2", "5V", 70, 35, "VOUT GND")
finish("regulator")

b = blank(dict(w=68, h=45))
component("Header3", "J1", "Input", 26, 37, "5V GND IN")
component("Resistor", "R1", "1k", 36, 46, "IN BASE")
component("Resistor", "R2", "100k", 40, 56, "BASE GND")
component("TO92", "Q1", "2N3904", 55, 46, "GND BASE SW")
component("Diode", "D1", "1N4148", 60, 34, "5V SW")
component("Header", "J2", "Coil", 81, 39, "5V SW")
finish("driver")

b = blank(dict(w=48, h=38))
component("DIP8", "U1", "ATtiny85-20P", 40, 36, "RESET PB3 PB4 GND PB0 PB1 PB2 VCC")
component("Header4", "J1", "Left", 25, 36, "RESET PB3 PB4 GND")
component("Header4", "J2", "Right", 62, 36, "VCC PB2 PB1 PB0")
component("Capacitor", "C1", "100nF", 43, 28, "GND VCC")
component("Resistor", "R1", "10k", 40, 51, "RESET VCC")
finish("breakout")

b = blank(dict(w=80, h=48))
component("Header5", "J1", "Host", 58, 49, "3V3 GND BCLK WS SD")
component("Header6", "J2", "Left", 28, 34, "3V3 GND BCLK WS SD GND")
component("Header6", "J3", "Right", 92, 34, "3V3 GND BCLK WS SD 3V3")
component("Capacitor", "C1", "100nF", 35, 31, "3V3 GND")
component("Capacitor", "C2", "100nF", 80, 31, "3V3 GND")
component("Resistor", "R1", "100k", 57, 33, "SD GND")
finish("stereo")
