"""Synthesize a bounded scalar Verilog expression with Yosys."""

import json
import os
from pathlib import Path
import re
import subprocess

GATES = {
    "0001": ("and", "08"),
    "1110": ("nand", "00"),
    "0111": ("or", "32"),
    "1000": ("nor", "02"),
    "0110": ("xor", "86"),
}


def tool(name):
    folder = Path(os.environ["PCB_HOME"]) / "toolchains/usr/bin"
    exe = folder / (name + (".exe" if os.name == "nt" else ""))
    if not exe.is_file():
        raise ValueError(
            f"{name} is unavailable. Lab tools currently require the Debian 13 development environment."
        )
    return exe.resolve()


def execute(name, *args):
    exe = tool(name)
    env = dict(
        PATH=str(exe.parent) + os.pathsep + os.defpath,
        LANG="C",
        TMPDIR=str(Path.cwd()),
        HOME=str(Path.cwd()),
    )
    p = subprocess.run(
        [exe, *args],
        capture_output=True,
        env=env,
        timeout=15,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if p.returncode:
        raise ValueError(name + ": " + p.stderr.decode(errors="replace")[:1200])
    return p.stdout.decode(errors="replace")


def synthesize(q, run):
    from designer import propose

    source = q["hdl"]
    if len(source) > 2000:
        raise ValueError("Module exceeds 2000 characters")
    m = re.fullmatch(
        r"\s*module\s+gate2\s*\(\s*input\s+a\s*,\s*input\s+b\s*,\s*output\s+y\s*\)\s*;\s*assign\s+y\s*=\s*([ab()&|^~! \t\r\n]{1,128});\s*endmodule\s*",
        source,
    )
    if not m:
        raise ValueError("Expected gate2 with one scalar Boolean assignment")
    Path("gate.v").write_text(
        "module gate2(input a,input b,output y); assign y = " + m[1] + "; endmodule"
    )
    script = "read_verilog gate.v; hierarchy -check -top gate2; proc; opt; techmap; opt; check -assert; write_json gate.json; "
    log = execute(
        "yosys",
        "-Q",
        "-T",
        "-p",
        script
        + "; ".join(
            f"eval -set a {a} -set b {b} -show y" for a in (0, 1) for b in (0, 1)
        ),
    )
    bits = "".join(re.findall(r"Eval result: .*? = 1'([01])\.", log))
    if bits not in GATES:
        raise ValueError(f"Truth vector {bits} has no qualified physical mapping")
    data = propose({"description": GATES[bits][0] + " gate"}, run)
    cells = json.loads(Path("gate.json").read_bytes())["modules"]["gate2"]["cells"]
    data.update(vector=bits, cells=[c["type"] for c in cells.values()])
    return data


def compile_avr(q):
    """Compile trusted local single-file lessons. Never load or execute host code."""
    source = q["source"]
    example = q["example"]
    if type(example) is not int or not 1 <= example <= 3:
        raise ValueError("Select example 1–3")
    if (
        not source.isascii()
        or len(source) > 16384
        or any(
            s in source
            for s in ("\\", "%:", "??", "/*", "*/", "\0", "_Pragma", "__", "asm")
        )
    ):
        raise ValueError(
            "Use a plain C lesson without assembly, pragmas or block comments"
        )
    for line in source.splitlines():
        if "#" in line and not re.fullmatch(
            r"#(?:include <(?:avr/io|util/delay|stdint|stdbool)\.h>|define F_CPU 16000000UL|(?:el)?if EXAMPLE == [123]|else|endif|error Select EXAMPLE 1, 2 or 3)",
            line.strip(),
        ):
            raise ValueError(
                "Only the sample preprocessor directives and local AVR headers are supported"
            )
    Path("lab.c").write_text(source, encoding="ascii")
    execute(
        "avr-gcc",
        "-mmcu=atmega328p",
        "-std=c11",
        "-Wall",
        "-Werror",
        "-Os",
        f"-DEXAMPLE={example}",
        "lab.c",
        "-o",
        "lab.elf",
    )
    execute("avr-objcopy", "-O", "ihex", "-R", ".eeprom", "lab.elf", "lab.hex")
    result = Path("lab.hex").read_text(encoding="ascii")
    if len(result) > 160000:
        raise ValueError("Program exceeds HEX import limit")
    return dict(hex=result, compiler=execute("avr-gcc", "-dumpfullversion").strip())
