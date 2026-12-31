"""Run only the shipped UART lesson, no guest uploads, flash or networking."""

import os
import selectors
import subprocess
import time
import hashlib
from pathlib import Path

TARGETS = {
    "esp32": ("0x40080000", "0x3ff40000"),
    "esp32s3": ("0x40378000", "0x60000000"),
}


def lesson(q):
    cpu = q["cpu"]
    n = q["step"]
    if cpu not in TARGETS or type(n) is not int or not 0 <= n <= 9:
        raise ValueError("Expected a supported Xtensa target and step 0–9")
    iram, uart = TARGETS[cpu]
    base = Path(os.environ["PCB_HOME"]) / "xtensa"
    cc = base / "xtensa-esp-elf/bin" / f"xtensa-{cpu}-elf-gcc"
    emulator = base / "qemu/bin/qemu-system-xtensa"
    if os.name != "posix" or not cc.is_file() or not emulator.is_file():
        raise ValueError(
            "Install the Espressif development tools on Debian with scripts/xtensa-tools.sh"
        )
    env = dict(
        PATH=str(cc.parent) + os.pathsep + os.defpath,
        LANG="C",
        HOME=str(Path.cwd()),
        TMPDIR=str(Path.cwd()),
    )
    Path("uart.c").write_bytes(
        (Path(__file__).resolve().parent / "firmware/uart.c").read_bytes()
    )
    Path("uart.ld").write_text(
        "ENTRY(_start) SECTIONS { . = "
        + iram
        + "; .text : { *(.literal*) *(.text*) *(.rodata*) } }"
    )
    subprocess.run(
        [
            cc,
            "-DUART=" + uart,
            "-mabi=call0",
            "-Os",
            "-nostdlib",
            "-ffreestanding",
            "-mtext-section-literals",
            "-Wl,-T,uart.ld",
            "-o",
            "uart.elf",
            "uart.c",
        ],
        env=env,
        timeout=15,
        check=True,
        capture_output=True,
    )
    expected = f">{n}:{20 * n:03d}\n".encode()
    output = b""
    with (
        subprocess.Popen(
            [
                emulator,
                "-machine",
                cpu,
                "-display",
                "none",
                "-monitor",
                "none",
                "-serial",
                "stdio",
                "-nic",
                "none",
                "-no-reboot",
                "-kernel",
                "uart.elf",
            ],
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as proc,
        selectors.DefaultSelector() as sel,
    ):
        try:
            sel.register(proc.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + 5
            sent = False
            while time.monotonic() < deadline and len(output) < 2048:
                if not sel.select(0.2):
                    continue
                data = os.read(proc.stdout.fileno(), 256)
                if not data:
                    break
                output += data
                if output.endswith(b">") and not sent:
                    proc.stdin.write(str(n).encode())
                    proc.stdin.flush()
                    sent = True
                if output.endswith(expected) and sent:
                    return dict(
                        cpu=cpu,
                        serial=output[-len(expected) :].decode().strip(),
                        elf=hashlib.sha256(Path("uart.elf").read_bytes()).hexdigest(),
                    )
        finally:
            proc.kill()
            proc.wait()
    raise ValueError("No matching QEMU UART response")
