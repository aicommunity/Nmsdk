import os
import shutil
import sys
from pathlib import Path

repo = Path(r"E:\Science-Repo\nmsdk-git")
console = repo / "Bin" / "Platform" / "Win" / "NeuroModelerConsole.exe"
os.environ["NMSDK_CONSOLE"] = str(console)
os.environ["PATH"] = str(console.parent) + r";C:\Qt\5.15.2\msvc2019_64\bin;" + os.environ.get("PATH", "")
script_dir = repo / "Bin" / "Configs" / "SpikeSamples" / "StructTrain" / "scripts"
sys.path.insert(0, str(script_dir))
import repro_cold_lib

def free_gib(_path=None):
    return shutil.disk_usage(repo).free / (1024 ** 3)

repro_cold_lib.free_gib = free_gib
import posttune_verify
posttune_verify.NM = console
posttune_verify.free_gib = free_gib
posttune_verify.main()
