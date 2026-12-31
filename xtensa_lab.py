"""Run only the shipped UART lesson, no guest uploads, flash or networking."""

import os
import selectors
import socket
from lab_packs import executable, environment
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
    sequence = q.get("sequence", str(n))
    limit = q.get("limit", 180)
    if (
        not isinstance(sequence, str)
        or not 1 <= len(sequence) <= 64
        or not all("0" <= d <= "9" for d in sequence)
    ):
        raise ValueError("Use 1–64 ASCII digits")
    if type(limit) is not int or not 1 <= limit <= 180:
        raise ValueError("Use a movement limit of 1–180 degrees")
    iram, uart = TARGETS[cpu]
    base = Path(os.environ["PCB_HOME"]) / "xtensa"
    cc = base / "xtensa-esp-elf/bin" / f"xtensa-{cpu}-elf-gcc"
    emulator = base / "qemu/bin/qemu-system-xtensa"
    if os.name == "nt":
        cc = executable(f"xtensa-{cpu}-elf-gcc")
        emulator = executable("qemu-system-xtensa")
    if not cc.is_file() or not emulator.is_file():
        raise ValueError("Install the Espressif tools first")
    env = environment(cc)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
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
            "-DSTACK_TOP=" + ("0x3ffb8000" if cpu == "esp32" else "0x3fc98000"),
            f"-DMAX_CHANGE={limit}",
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
        creationflags=flags,
        timeout=15,
        check=True,
        capture_output=True,
    )
    # Windows selectors cannot poll QEMU's stdio pipes. Use a loopback UART
    # client connected to a single-use host socket. The guest has no NIC.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(10)
        return exchange(listener, emulator, sequence, limit, flags, cpu)


def exchange(listener, emulator, sequence, limit, flags, cpu):
    frames = []
    position = 0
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
                f"tcp:127.0.0.1:{listener.getsockname()[1]}",
                "-nic",
                "none",
                "-no-reboot",
                "-kernel",
                "uart.elf",
            ],
            env=environment(emulator),
            creationflags=flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as proc,
        selectors.DefaultSelector() as sel,
    ):
        channel = None
        try:
            channel, _ = listener.accept()
            listener.close()
            sel.register(channel, selectors.EVENT_READ)
            deadline = time.monotonic() + 5
            sent = False
            while time.monotonic() < deadline and len(output) < 2048:
                if not sel.select(0.2):
                    continue
                data = channel.recv(256)
                if not data:
                    break
                output += data
                if not sent:
                    if b">" not in output:
                        continue
                    output = output[output.index(b">") :]
                if not output.endswith(b">"):
                    continue
                if sent:
                    target = int(digit) * 20
                    position += max(-limit, min(limit, target - position))
                    frame = f">{digit}:{position:03d}"
                    if output != (frame + "\n>").encode():
                        raise ValueError("Unexpected position response from guest")
                    frames.append(frame)
                    if len(frames) == len(sequence):
                        return dict(
                            cpu=cpu,
                            serial=frame,
                            frames=frames,
                            elf=hashlib.sha256(
                                Path("uart.elf").read_bytes()
                            ).hexdigest(),
                        )
                digit = sequence[len(frames)]
                output = b">"
                channel.sendall(digit.encode())
                sent = True
        finally:
            if channel is not None:
                channel.close()
            proc.kill()
            proc.wait()
    raise ValueError("No matching QEMU UART response")
