from importlib.metadata import distribution
import shutil

import pytest
from desktop.wheel_audit import inventory


def test_staged_milling_wheel(tmp_path):
    for f in distribution("pyclipper").files:
        if f.suffix == ".pyc":
            continue
        dest = tmp_path / f
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(f.locate(), dest)
    assert inventory(tmp_path)["pyclipper"]["version"] == "1.3.0.post6"
    foreign = tmp_path / "unknown.dll"
    foreign.write_bytes(b"unexpected")
    with pytest.raises(ValueError, match="Unattributed"):
        inventory(tmp_path)
    foreign.unlink()
    source = tmp_path / "pyclipper/__init__.py"
    source.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Record mismatch"):
        inventory(tmp_path)
    record = next(tmp_path.glob("*.dist-info/RECORD"))
    record.write_text("../outside,bad,1\n")
    with pytest.raises(ValueError, match="Outside worker"):
        inventory(tmp_path)
