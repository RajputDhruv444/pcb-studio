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
    multiple = re.fullmatch(
        r"\s*module\s+logic3\s*\(\s*input\s+a\s*,\s*input\s+b\s*,\s*input\s+c\s*,\s*output\s+y\s*,\s*output\s+z\s*\)\s*;"
        r"\s*assign\s+y\s*=\s*([abc()&|^~! \t\r\n]{1,128});"
        r"\s*assign\s+z\s*=\s*([abc()&|^~! \t\r\n]{1,128});\s*endmodule\s*",
        source,
    )
    simple = re.fullmatch(
        r"\s*module\s+gate2\s*\(\s*input\s+a\s*,\s*input\s+b\s*,\s*output\s+y\s*\)\s*;\s*assign\s+y\s*=\s*([ab()&|^~! \t\r\n]{1,128});\s*endmodule\s*",
        source,
    )
    if not (multiple or simple):
        raise ValueError(
            "Use the gate2 or logic3 template with scalar Boolean assignments"
        )
    Path("gate.v").write_text(source)
    top, inputs, outputs = ("logic3", "abc", "yz") if multiple else ("gate2", "ab", "y")
    vectors = range(2 ** len(inputs))
    commands = []
    for i in vectors:
        values = format(i, f"0{len(inputs)}b")
        settings = " ".join(f"-set {n} {v}" for n, v in zip(inputs, values))
        commands.extend(f"eval {settings} -show {port}" for port in outputs)
    script = f"read_verilog gate.v; hierarchy -check -top {top}; proc; opt; techmap; opt; check -assert; write_json gate.json; "
    log = execute(
        "yosys",
        "-Q",
        "-T",
        "-p",
        script + "; ".join(commands),
    )
    bits = "".join(re.findall(r"Eval result: .*? = 1'([01])\.", log))
    ports = ",".join(inputs)
    result = ",".join(outputs)
    Path("bench.v").write_text(f"""module bench;
reg {ports};
wire {result};
{top} dut({ports},{result});
integer i;
initial begin
  $dumpfile("response.vcd");
  $dumpvars(0,bench);
  for(i=0;i<{len(vectors)};i=i+1) begin
    {{{ports}}}=i[{len(inputs) - 1}:0]; #10; $display("Y=%b",{{{result}}});
  end
  $finish;
end
endmodule""")
    execute("iverilog", "-g2012", "-o", "bench.vvp", "gate.v", "bench.v")
    sim = execute("vvp", "bench.vvp")
    if len(bits) != len(vectors) * len(outputs) or bits != "".join(
        re.findall(r"Y=([01]+)", sim)
    ):
        raise ValueError("Icarus and Yosys disagree on the truth table")
    cells = json.loads(Path("gate.json").read_bytes())["modules"][top]["cells"]
    return dict(
        vector=bits,
        inputs=inputs,
        outputs=outputs,
        cells=[c["type"] for c in cells.values()],
        vcd=Path("response.vcd").read_text(),
    )


def synthesize(q, run):
    from designer import propose

    result = evaluate(q)
    bits = result["vector"]
    if result["inputs"] == "abc":
        graph = json.loads(Path("gate.json").read_bytes())["modules"]["logic3"]
        data = propose({"description": "logic3"}, run, graph=graph)
        data.update(result)
        return data
    if bits not in GATES:
        raise ValueError(f"Truth vector {bits} has no qualified physical mapping")
    data = propose({"description": GATES[bits][0] + " gate"}, run)
    data.update(result)
    return data


def compile_avr(q):
    """Compile trusted local single-file lessons. Never load or execute host code."""
    source = q["source"]
    example = q["example"]
    if type(example) is not int or not 1 <= example <= 6:
        raise ValueError("Select example 1–6")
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
            r"#(?:include <(?:avr/io|util/delay|stdint|stdbool)\.h>|define F_CPU 16000000UL|(?:el)?if EXAMPLE == [123456]|else|endif|error Select EXAMPLE 1 to [46])",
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


def physical_logic(graph, part):
    """Bind scalar Yosys bit identifiers to the checked SOT-23-5 pin order."""
    types = {"$_AND_": "08", "$_OR_": "32", "$_XOR_": "86", "$_NOT_": "02"}
    ports = {p["bits"][0]: n.upper() for n, p in graph["ports"].items()}
    cells = list(graph["cells"].values())
    if len(ports) != 5 or any(type(v) is not int for v in ports):
        raise ValueError("Physical outputs must be distinct driven nets")
    if not 1 <= len(cells) <= 8:
        raise ValueError("Mapping supports one to eight scalar cells")
    part(
        "J2",
        "Connector_Generic:Conn_01x05",
        "Header5",
        "Logic",
        135,
        425,
        "A",
        "B",
        "C",
        "Y",
        "Z",
    )
    for i, cell in enumerate(cells):
        code = types.get(cell["type"])
        if not code:
            raise ValueError(f"No physical mapping for {cell['type']}")
        pins = {}
        for name, bits in cell["connections"].items():
            if len(bits) != 1 or type(bits[0]) is not int:
                raise ValueError("Constants and buses are simulation only")
            pins[name] = ports.get(bits[0], f"N{bits[0]}")
        x, y = 330 + i % 4 * 198, 145 + i // 4 * 350
        part(
            f"U{i + 1}",
            f"74xGxx:74LVC1G{code}",
            "Package_TO_SOT_SMD:SOT-23-5",
            f"SN74LVC1G{code}DBVR",
            x,
            y,
            pins["A"],
            pins.get("B", pins["A"]),
            "GND",
            pins["Y"],
            "VCC",
        )
        part(f"C{i + 1}", "Device:C", "Capacitor", "100nF", x, y + 136, "VCC", "GND")
    return (
        f"{len(cells)} discrete LVC gates. J1 regulated 3.3 V and GND. "
        "J2 A, B, C, Y, Z. Drive all inputs. Place each capacitor by its IC. "
        "Combinational truth table only. Review propagation delays and glitches."
    )
