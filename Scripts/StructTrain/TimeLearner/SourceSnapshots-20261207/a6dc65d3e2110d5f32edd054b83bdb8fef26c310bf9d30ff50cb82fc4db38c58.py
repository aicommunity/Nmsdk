import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

repo = Path(sys.argv[1])
console = Path(sys.argv[2])
variant = sys.argv[3]
args = sys.argv[4:]
os.environ['NMSDK_CONSOLE'] = str(console)
qt_bin = Path(r'C:\Qt\5.15.2\msvc2019_64\bin')
vcpkg_bin = Path(r'E:\Science-Repo\nmsdk-git\build\win-vs2019-release-localqt\vcpkg_installed\x64-windows-v142\bin')
os.environ['PATH'] = str(console.parent) + os.pathsep + str(qt_bin) + os.pathsep + str(vcpkg_bin) + os.pathsep + os.environ.get('PATH', '')
script_dir = repo / 'Bin' / 'Configs' / 'SpikeSamples' / 'StructTrain' / 'scripts'
sys.path.insert(0, str(script_dir))
import repro_cold_lib

def free_gib(_path=None):
    return shutil.disk_usage(repo).free / (1024 ** 3)

repro_cold_lib.free_gib = free_gib
import posttune_verify as pv
pv.NM = console
pv.free_gib = free_gib
original_prepare = pv.prepare_clean_case
binary_sha256 = hashlib.sha256(console.read_bytes()).hexdigest()

def prepare_with_provenance(case_name, archive_root):
    work = original_prepare(case_name, archive_root)
    metadata = {
        'case': case_name,
        'variant': variant,
        'root_commit': '4a5b36b3ac1639d9e2d7a631c119cca4815c2657',
        'pulse_lib_commit': '2bb72a3b6b28812c7b00382929f7461bc9faff30',
        'bin_commit': '2a55692',
        'console': str(console),
        'console_sha256': binary_sha256,
        'cold_tip_resistance': repro_cold_lib.TIPR_COLD,
        'started_utc': datetime.now(timezone.utc).isoformat(),
        'sync_intervention': (
            'C++: skip ChangeSynapseResistanceStatus only in kPhaseSync; '
            'compiled in both Classic and Branch trainers; uncommitted diagnostic binary'
            if variant == 'freeze-r-during-sync'
            else 'none'
        ),
    }
    (work / 'experiment_binary.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    return work

pv.prepare_clean_case = prepare_with_provenance
sys.argv = [str(pv.__file__), *args]
pv.main()
