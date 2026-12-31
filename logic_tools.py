"""Synthesize a bounded scalar Verilog expression with Yosys."""

import json
import os
from pathlib import Path
import re
import subprocess
from lab_packs import executable, environment

GATES = {
    "0001": ("and", "08"),
    "1110": ("nand", "00"),
    "0111": ("or", "32"),
    "1000": ("nor", "02"),
    "0110": ("xor", "86"),
}


def tool(name):
    if os.name == "nt":
        return executable(name)
    folder = Path(os.environ["PCB_HOME"]) / "toolchains/usr/bin"
    exe = folder / (name + (".exe" if os.name == "nt" else ""))
    if not exe.is_file():
        raise ValueError(
            f"{name} is unavailable. Lab tools currently require the Debian 13 development environment."
        )
    return exe.resolve()


def execute(name, *args):
    exe = tool(name)
    env = environment(exe)
    if name == "iverilog" and os.name != "nt":
        args = ("-B", exe.parent.parent / "lib/x86_64-linux-gnu/ivl", *args)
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


def evaluate(q):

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
    Path("bench.v").write_text("""module bench;
reg a,b;
wire y;
gate2 dut(a,b,y);
integer i;
initial begin
  $dumpfile("response.vcd");
  $dumpvars(0,bench);
  for(i=0;i<4;i=i+1) begin
    {a,b}=i[1:0]; #10; $display("Y=%b",y);
  end
  $finish;
end
endmodule""")
    execute("iverilog", "-g2012", "-o", "bench.vvp", "gate.v", "bench.v")
    sim = execute("vvp", "bench.vvp")
    if len(bits) != 4 or bits != "".join(re.findall(r"Y=([01])", sim)):
        raise ValueError("Icarus and Yosys disagree on the truth table")
    cells = json.loads(Path("gate.json").read_bytes())["modules"]["gate2"]["cells"]
    return dict(vector=bits, cells=[c["type"] for c in cells.values()],
                vcd=Path("response.vcd").read_text())


def synthesize(q, run):
    from designer import propose
    result = evaluate(q)
    bits = result["vector"]
    if bits not in GATES:
        raise ValueError(f"Truth vector {bits} has no qualified physical mapping")
    data = propose({"description": GATES[bits][0] + " gate"}, run)
    data.update(result)
    return data


def compile_avr(q):
    """Compile trusted local single-file lessons. Never load or execute host code."""
    source = q["source"]
    example = q["example"]
    if type(example) is not int or not 1 <= example <= 4:
        raise ValueError("Select example 1–4")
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
            r"#(?:include <(?:avr/io|util/delay|stdint|stdbool)\.h>|define F_CPU 16000000UL|(?:el)?if EXAMPLE == [1234]|else|endif|error Select EXAMPLE 1 to 4)",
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
