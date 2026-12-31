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


# Rebuild a single numeric model card instead of forwarding an arbitrary deck.
def model_card(text, expected):
    supported = {
        "D": "IS N RS CJO VJ M TT BV IBV EG XTI",
        "NPN": "IS BF BR NF NR VAF VAR IKF IKR ISE ISC NE NC RB RC RE CJE CJC TF TR",
        "NMOS": "LEVEL VTO KP LAMBDA GAMMA PHI RD RS CGSO CGDO CBD CBS",
    }
    family = {"PNP": "NPN", "PMOS": "NMOS"}.get(expected, expected)
    if len(text) > 8192 or not text.isascii():
        raise ValueError("Use one ASCII .model card under 8 KB")
    lines = [
        l.strip()
        for l in text.splitlines()
        if l.strip() and not l.lstrip().startswith("*")
    ]
    if not lines or any(not l.startswith("+") for l in lines[1:]):
        raise ValueError("Only a .model card with + continuations is supported")
    m = re.fullmatch(
        r"\.MODEL\s+[\w.-]+\s+" + expected + r"\s*\(([^()]*)\)",
        " ".join([lines[0], *[l[1:] for l in lines[1:]]]).upper(),
    )
    if not m:
        raise ValueError(f"Expected .model name {expected}(...)")
    params = {}
    factors = {
        "": 1,
        "F": 1e-15,
        "P": 1e-12,
        "N": 1e-9,
        "U": 1e-6,
        "M": 1e-3,
        "K": 1e3,
        "MEG": 1e6,
        "G": 1e9,
    }
    for token in re.split(r"[,\s]+", re.sub(r"\s*=\s*", "=", m[1].strip())):
        match = re.fullmatch(
            r"([A-Z]+)=([+-]?(?:\d+\.?\d*|\.\d+)(?:E[+-]?\d+)?)(MEG|[FPNUMKG]?)", token
        )
        if not match or match[1] not in supported[family].split() or match[1] in params:
            raise ValueError(f"Unsupported or duplicate model parameter {token[:32]}")
        key = match[1]
        value = float(match[2]) * factors[match[3]]
        if (
            not math.isfinite(value)
            or abs(value) > 1e12
            or (value < 0 and key != "VTO")
        ):
            raise ValueError("Parameter outside supported numeric range")
        if key == "LEVEL" and value != 1:
            raise ValueError("Only level 1 MOSFETs are supported")
        params[key] = value
    return (
        ".model device "
        + expected
        + "("
        + " ".join(f"{k}={v:.15g}" for k, v in params.items())
        + ")"
    )


def fixture_model(q, kind, default):
    return (
        model_card(q["model"], kind)
        if q.get("model", "").strip()
        else ".model device " + kind + "(" + default + ")"
    )


def simulate(b, q):
    mode = q["mode"]
    volts = float(q["volts"])
    if not 0.001 <= volts <= 50:
        raise ValueError("Use a source from 1 mV to 50 V")
    fixture = q.get("fixture")
    if fixture in ("npn", "pnp", "mosfet", "pmos", "diode"):
        if volts > 5:
            raise ValueError("Use 0–5 V input")
        if fixture == "diode":
            lines = [
                "R1 drive out 1k",
                "D1 out 0 device",
                fixture_model(q, "D", "IS=4e-9 N=1.9 RS=0.6"),
            ]
        else:
            high = fixture in ("pnp", "pmos")
            supply, load = ("rail", "0") if high else ("0", "rail")
            lines = ["Vcc rail 0 5", f"Rload {load} out 1k"]
            if fixture in ("npn", "pnp"):
                lines.extend(
                    [
                        "Rb drive base 10k",
                        f"Q1 out base {supply} device",
                        fixture_model(q, fixture.upper(), "IS=1e-14 BF=100"),
                    ]
                )
            else:
                threshold = "-1.5" if high else "1.5"
                lines.extend(
                    [
                        f"M1 out drive {supply} {supply} device L=10u W=100u",
                        fixture_model(
                            q,
                            "PMOS" if high else "NMOS",
                            f"level=1 vto={threshold} kp=1m lambda=.02",
                        ),
                    ]
                )
        return solve(mode, volts, lines, "drive", "out")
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
