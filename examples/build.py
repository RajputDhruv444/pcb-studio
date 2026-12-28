from design import blank, add, p

b = blank(dict(w=45, h=30))
add(b, "Header", "J1", "5V", 26, 34, {"1": "VCC", "2": "GND"})
add(b, "Resistor", "R1", "470R", 36, 29, {"1": "VCC", "2": "LED_A"})
add(b, "LED", "D1", "Red", 52, 37, {"1": "GND", "2": "LED_A"})
assert p.SaveBoard("examples/indicator.kicad_pcb", b)
