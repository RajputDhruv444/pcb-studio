"""Qualify only the three trusted parts in the Studio test project."""

from pathlib import Path
import subprocess
import re


def check_assembly(cli, board, env):
    board = Path(board).resolve()
    target = board.with_name("indicator-assembly.step")
    subprocess.run(
        [str(cli), "pcb", "export", "step", "-o", str(target), str(board)],
        env=env,
        cwd=board.parent,
        check=True,
        timeout=100,
    )
    content = target.read_bytes()
    refs = set(
        re.findall(rb"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','(.*?)',", content)
    )
    assert {b"R1", b"J1", b"D1"} <= refs, refs
    assert all(
        name in content
        for name in [b"LED_D5.0mm", b"R_Axial_DIN0207", b"PinHeader_1x02"]
    )
