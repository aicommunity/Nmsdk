"""Run one fresh process per registered case. No training and no reuse of prior output."""
from pathlib import Path
import hashlib
import json
import os
import resource
import subprocess
import sys
import time
import shutil
import re

root = Path.cwd()
p = root / "protocol"
cases = json.loads((p / "cases.json").read_text())
assert sys.platform == "linux" and os.uname().nodename == "M40"
assert (root / "logs/executable.txt").is_file()
exe = (root / (root / "logs/executable.txt").read_text().strip()).resolve(strict=True)
assert exe.is_relative_to(root) and exe.name == "Uni01"
assert re.fullmatch(r"[a-z]+[0-9]{2}", sys.argv[1])
chosen = sys.argv[2:] or list(cases)
assert all(name in cases for name in chosen)
subprocess.run(["sha256sum","-c","--quiet",str(p / "frozen.sha256")],check=True)
out = root / "raw" / sys.argv[1]
out.mkdir()
resource.setrlimit(resource.RLIMIT_CORE, (0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(16*1024**2,16*1024**2))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
info = dict(exe=sha(exe), ini=sha(exe.with_name("NeuroModelerConsole.ini")), host=os.uname().nodename,
            start=time.time(), cases=chosen, frozen=sha(p/"frozen.sha256"),
            tools={f.name:sha(f) for f in (root/"tools").iterdir() if f.is_file()})
(out/"manifest.json").write_text(json.dumps(info,indent=2))
fails = 0
for name in chosen:
    assert shutil.disk_usage(out).free > 50*1024**3
    assert sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) < 128*1024**2
    env = dict(os.environ,QT_QPA_PLATFORM="offscreen", OMP_NUM_THREADS="1",
               TMPDIR=str(root/"logs/tmp"),TIMELEARNER_EXECUTION_OUTPUT=str(out/name))
    started = time.monotonic()
    with (out / (name+".log")).open("xb") as log:
        proc=subprocess.run([exe, p/"cases.json",name,out/name],cwd=out,
                            env=env,stdout=log,stderr=subprocess.STDOUT,timeout=60)
    print(name,proc.returncode,round(time.monotonic()-started,4),flush=True)
    if proc.returncode:
        fails += 1
        if fails>=2: break
if fails: raise SystemExit(1)
print("complete",len(chosen),flush=True)
