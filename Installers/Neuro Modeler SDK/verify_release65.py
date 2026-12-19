"""Verify the two ZIP sections of our Actual Installer 6.5 release in the staging folder."""
import io
import zipfile
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O")
data = Path("NeuroModelerQt-1.2.4.0.exe").read_bytes()
assert data.startswith(b"MZ") and data[-13:-10] == b"ZYX"
split = len(data) - 13 - int(data[-10:])
with zipfile.ZipFile(io.BytesIO(data[split:-13])) as meta:
    assert meta.testzip() is None
    ini = meta.read("aisetup.ini").decode("mbcs").splitlines()
    for setting in ("AIVer=6.5", "AppVersion=1.2.4.0", "64-bit=1",
                    r"MainExecutable=<InstallDir>\Bin\Platform\Win\NeuroModeler.exe"):
        assert setting in ini
entries = [s for s in ini[ini.index("[Files]")+1:] if s]
assert f"TotalFiles={len(entries)}" in ini
base = Path("InstallSourcesQt")
expected = {str(f.relative_to(base)): f for f in base.rglob("*") if f.is_file()}
expected["Uninstall.exe"] = Path(r"C:\Program Files (x86)\Actual Installer\Data\Uninstall3.exe")
target = Path("verified")
target.mkdir()
with zipfile.ZipFile(io.BytesIO(data[:split])) as payload:
    assert len(entries) == len(payload.infolist()) == len(expected)
    for i, line in enumerate(entries):
        name, dest = line.split("=", 1)
        assert name == str(i) and dest.startswith("<InstallDir>\\")
        path = dest.split("?", 1)[0].split("\\", 1)[1]
        content = payload.read(name)
        assert content == expected.pop(path).read_bytes(), path
        (target / path).parent.mkdir(parents=True, exist_ok=True)
        (target / path).write_bytes(content)
assert not expected
print(len(entries), "files verified")
