"""Generate passive circuits or a fixed generic transistor fixture. No netlist text or commands from callers."""

import ctypes as c
import math, os, re
from pathlib import Path
from design import library


class Vector(c.Structure):
    _fields_ = [
        ("name", c.c_char_p),
        ("type", c.c_int),
        ("flags", c.c_short),
        ("real", c.POINTER(c.c_double)),
        ("complex", c.POINTER(c.c_double)),
        ("length", c.c_int),
    ]


def component_value(value, kind):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(meg|[pnumkMµ]?)(?:[ΩRFH])?", value)
    if not m:
        raise ValueError(f"Invalid {kind} value. Use 470R, 1k or 100nF.")
    result = (
        float(m[1])
        * {
            "": 1,
            "k": 1e3,
            "p": 1e-12,
            "n": 1e-9,
            "u": 1e-6,
            "µ": 1e-6,
            "m": 0.001,
            "meg": 1e6,
            "M": 1e6,
        }[m[2]]
    )
    if not 1e-15 <= result <= 1e10:
        raise ValueError("Passive value out of range")
    return result


def simulate(b, q):
    mode = q["mode"]
    volts = float(q["volts"])
    if not 0.001 <= volts <= 50:
        raise ValueError("Use a source from 1 mV to 50 V")
    if q.get("fixture") == "npn":
        if volts > 5:
            raise ValueError("Use a 0–5 V input")
        return solve(
            mode,
            volts,
            [
                "Vcc rail 0 5",
                "Rb drive base 10k",
                "Rc rail out 1k",
                "Q1 out base 0 generic",
                ".model generic NPN(IS=1e-14 BF=100)",
            ],
            "drive",
            "out",
        )
    if q.get("fixture") == "mosfet":
        if volts > 5:
            raise ValueError("Limit gate sweep to 5 V")
        return solve(
            mode,
            volts,
            [
                "Vcc rail 0 5",
                "Rd rail out 1k",
                "M1 out drive 0 0 nch L=10u W=100u",
                ".model nch NMOS(level=1 vto=1.5 kp=1m lambda=.02)",
            ],
            "drive",
            "out",
        )
    nodes = {"GND": "0"}
    lines = []
    models = set()
    for i, f in enumerate(b.GetFootprints()):
        fp = str(f.GetFPID().GetLibNickname()) + "/" + str(f.GetFPID().GetLibItemName())
        if fp == library["Header"]:
            continue
        kind = {library[n]: n[0] for n in ("Resistor", "Capacitor", "Inductor")}.get(fp)
        if q.get("fixture") == "junctions" and fp in (library["LED"], library["Diode"]):
            kind = "D"
        if not kind:
            raise ValueError(f"{f.GetReference()} has no verified passive model")
        pins = {pad.GetNumber(): pad.GetNetname() for pad in f.Pads()}
        if set(pins) != {"1", "2"} or not all(pins.values()) or pins["1"] == pins["2"]:
            raise ValueError("Check passive pin assignments")
        a, z = [nodes.setdefault(pins[k], f"n{len(nodes)}") for k in ("1", "2")]
        if kind == "D":
            model = "red" if fp == library["LED"] else "silicon"
            models.add(model)
            lines.append(f"D{i} {z} {a} {model}")
            continue
        lines.append(f"{kind}{i} {a} {z} {component_value(f.GetValue(), kind):g}")
    if not lines or len(lines) > 200 or not any(" 0 " in line for line in lines):
        raise ValueError("Connect 1–200 passive parts including GND")
    if (
        q["source"] not in nodes
        or q["probe"] not in nodes
        or "GND" in (q["source"], q["probe"])
    ):
        raise ValueError("Select valid source and probe nets")
    if "red" in models:
        lines.append(".model red D(IS=1e-18 N=2 RS=8)")
    if "silicon" in models:
        lines.append(".model silicon D(IS=4e-9 N=1.9 RS=0.6)")
    return solve(mode, volts, lines, nodes[q["source"]], nodes[q["probe"]])


def solve(mode, volts, lines, source, probe):
    commands = {
        "op": "op",
        "ac": "ac dec 40 1 1e6",
        "dc": f"dc vdrive 0 {volts:g} {volts / 100:.12g}",
        "tran": "tran 1u 5m",
    }
    cmd = commands[mode]
    drive = (
        f"pulse(0 {volts:g} 1u 1u 1u 2m 4m)" if mode == "tran" else f"DC {volts:g} AC 1"
    )
    deck = [
        "PCB Studio model test",
        f"Vdrive {source} 0 {drive}",
        *lines,
        ".end",
    ]
    if os.name == "nt":
        import sys

        directory = Path(sys.executable).parent
        path = next(
            (
                directory / name
                for name in ["ngspice.dll", "libngspice-0.dll", "ngspice-0.dll"]
                if (directory / name).exists()
            ),
            None,
        )
        if not path:
            raise ValueError("ngspice unavailable in this KiCad installation")
    else:
        path = "libngspice.so.0"
    spice = c.CDLL(str(path))
    output = []
    callback = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)(
        lambda line, *_: output.append(line) or 0
    )
    exiting = c.CFUNCTYPE(c.c_int, c.c_int, c.c_bool, c.c_bool, c.c_int, c.c_void_p)(
        lambda *_: 0
    )
    spice.ngSpice_Init(callback, None, exiting, None, None, None, None)
    spice.ngGet_Vec_Info.restype = c.POINTER(Vector)
    values = (c.c_char_p * (len(deck) + 1))(*(s.encode("ascii") for s in deck), None)
    if spice.ngSpice_Circ(values) or spice.ngSpice_Command(cmd.encode()):
        raise ValueError("Simulation failed")
    if any(re.search(b"error|singular matrix|aborted|failed", s, re.I) for s in output):
        raise ValueError("Check for floating nets or a singular circuit")

    def vector(name):
        ptr = spice.ngGet_Vec_Info(name.encode())
        if not ptr or not 0 < ptr.contents.length <= 50000:
            raise ValueError("Missing or oversized result")
        v = ptr.contents
        return [
            complex(v.complex[2 * i], v.complex[2 * i + 1])
            if v.complex
            else complex(v.real[i])
            for i in range(v.length)
        ]

    y = vector(probe)
    x = (
        [complex(volts)]
        if mode == "op"
        else vector({"ac": "frequency", "dc": "v-sweep", "tran": "time"}[mode])
    )
    current = vector("vdrive#branch")
    rows = [
        [
            a.real,
            abs(v) if mode == "ac" else v.real,
            abs(i) if mode == "ac" else -i.real,
            math.degrees(math.atan2(v.imag, v.real)) if mode == "ac" else 0,
        ]
        for a, v, i in zip(x, y, current, strict=True)
    ]
    if not all(math.isfinite(n) for r in rows for n in r):
        raise ValueError("Non-finite result")
    return dict(rows=rows, deck="\n".join(deck), mode=mode)
