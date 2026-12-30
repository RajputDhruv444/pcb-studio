"""Search E24 combinations, bound tolerances and confirm a nominal operating point."""

import math, re
from simulation import solve

E24 = (
    10,
    11,
    12,
    13,
    15,
    16,
    18,
    20,
    22,
    24,
    27,
    30,
    33,
    36,
    39,
    43,
    47,
    51,
    56,
    62,
    68,
    75,
    82,
    91,
)
OHMS = [v * n for v in E24 for n in (10, 100, 1000, 10000)]
NUM = r"(\d{1,5}(?:\.\d{1,4})?)"


def propose_passive(text, part, supply):
    divider = re.fullmatch(
        rf"{NUM}\s*v\s+(?:to|→)\s*{NUM}\s*v divider(?: into {NUM}\s*k(?:ohm|Ω|ω)?)?",
        text,
    )
    rc = re.fullmatch(rf"{NUM}\s*v (low|high)[ -]?pass (?:at )?{NUM}\s*(k?)hz", text)
    if not (divider or rc):
        return
    vin = float((divider or rc)[1])
    if not 1 <= vin <= 24:
        raise ValueError("Use 1–24 V")
    supply("VIN", f"{vin:g}V")
    if divider:
        target = float(divider[2])
        load = float(divider[3]) * 1000 if divider[3] else math.inf
        if not (0 < target < vin and load >= 1000):
            raise ValueError("Output must be below input. Load must be at least 1 kΩ.")

        def voltage(a, b):
            return vin / (1 + a / b + a / load)

        def candidates():
            for a in OHMS:
                for b in OHMS:
                    nominal = voltage(a, b)
                    low = voltage(1.01 * a, 0.99 * b)
                    high = voltage(0.99 * a, 1.01 * b)
                    current = (vin - low) / (0.99 * a)
                    if (
                        current > 0.005
                        or high**2 / (0.99 * b) > 0.125
                        or current**2 * 1.01 * a > 0.125
                    ):
                        continue
                    yield (
                        max(high - target, target - low) / target,
                        abs(math.log(a / b)) + abs(math.log((a + b) / 20000)),
                        a,
                        b,
                        nominal,
                        low,
                        high,
                        current,
                    )

        best = min(candidates(), default=None)
        if not best or best[0] > 0.05:
            raise ValueError(
                "No E24 solution within 5% worst-case error and 5 mA input limit"
            )
        _, _, a, b, nominal, low, high, current = best
        part("R1", "Device:R", "Resistor", f"{a}R", 415, 145, "VIN", "OUT")
        part("R2", "Device:R", "Resistor", f"{b}R", 615, 365, "OUT", "GND")
        deck = [f"R1 in out {a}", f"R2 out 0 {b}"]
        if math.isfinite(load):
            deck.append(f"Rload out 0 {load:g}")
        result = solve("op", vin, deck, "in", "out")
        if abs(result["rows"][0][1] - nominal) > 0.0001:
            raise ValueError("SPICE mismatch")
        condition = f"external {load:g} Ω load" if math.isfinite(load) else "no load"
        note = f"ngspice {nominal:.4f} V with {condition}. At ±1% resistors, {low:.4f}–{high:.4f} V with ideal source and fixed load. Input ≤{current * 1000:.3f} mA. Check power derating. External load is not included."
    else:
        cutoff = float(rc[3]) * (1000 if rc[4] else 1)
        if not 10 <= cutoff <= 100000:
            raise ValueError("Use 10 Hz–100 kHz")
        _, _, r, c, f = min(
            (abs(f / cutoff - 1), abs(math.log(r / 10000)), r, c, f)
            for r in OHMS
            if 1000 <= r <= 100000
            for power in (1, 10, 100, 1000, 10000, 100000)
            for value in E24
            for c in [power * value]
            if 100 <= c <= 1000000
            for f in [1e12 / (2 * math.pi * r * c)]
        )
        low = rc[2] == "low"
        branch = ("VIN", "OUT")
        shunt = ("OUT", "GND")
        part(
            "R1", "Device:R", "Resistor", f"{r}R", 415, 145, *(branch if low else shunt)
        )
        part(
            "C1",
            "Device:C",
            "Capacitor",
            f"{c}pF",
            615,
            365,
            *(shunt if low else branch),
        )
        deck = [
            f"R1 {'in out' if low else 'out 0'} {r}",
            f"C1 {'out 0' if low else 'in out'} {c}p",
        ]
        rows = solve("ac", vin, deck, "in", "out")["rows"]
        freq, gain, *_ = min(rows, key=lambda row: abs(row[0] - f))
        if abs(gain - 2**-0.5) > 0.02:
            raise ValueError("SPICE cutoff mismatch")
        note = f"Unloaded {rc[2]}-pass. Nominal {f:.2f} Hz. ±1% R and ±5% C yield {f / 1.01 / 1.05:.2f}–{f / 0.99 / 0.95:.2f} Hz. ngspice {20 * math.log10(gain):.2f} dB at {freq:.2f} Hz. Verify source impedance and capacitor rating."
    part(
        "J2", "Connector_Generic:Conn_01x02", "Header", "Output", 870, 245, "OUT", "GND"
    )
    return note
