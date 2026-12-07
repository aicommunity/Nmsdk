import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

repo = Path(sys.argv[1])
console = Path(sys.argv[2])
case_name = sys.argv[3]
variant = 'freeze-all-r-during-sync'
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
case = pv.CASES[case_name]
work = pv.prepare_clean_case(case_name, Path(case['root']))
train = work / 'Train'
pv.soft_cold_reset_train(train, autosave_model_s=10)
from repro_cold_lib import ensure_tag_after, sync_estdelay_from_gold

gold = case.get('gold')
if gold is not None:
    sync_estdelay_from_gold(train, Path(gold) / 'Train')
for rel in ('Parameters_00.xml', 'Model_00.xml'):
    path = train / rel
    if not path.is_file():
        continue
    text = path.read_text(encoding='utf-8')
    text = ensure_tag_after(text, 'IterationGap', 'AutoScaleIterationGap', '1', attrs=' Type="b" PType="257" IoType="17"')
    text = pv.set_tag(text, 'AutoScaleIterationGap', '1', 1)
    text = ensure_tag_after(text, 'IsNeedToTrain', 'EnablePostTrainTuning', '1')
    text = pv.set_tag(text, 'EnablePostTrainTuning', '1', 1)
    path.write_text(text, encoding='utf-8')

binary_sha256 = hashlib.sha256(console.read_bytes()).hexdigest()
metadata = {
    'case': case_name,
    'variant': variant,
    'root_commit': '4a5b36b3ac1639d9e2d7a631c119cca4815c2657',
    'pulse_lib_commit': '2bb72a3b6b28812c7b00382929f7461bc9faff30',
    'bin_commit': '2a55692',
    'console': str(console),
    'console_sha256': binary_sha256,
    'cold_tip_resistance': repro_cold_lib.TIPR_COLD,
    'train_t_model_seconds': case['train_t'],
    'sync_intervention': (
        'Temporary C++ diagnostic build in both trainers: skip '
        'ChangeSynapseResistanceStatus and FeedforwardResistanceOnLengthGrow '
        'during kPhaseSync only. Process stops after first eol_sync=1 audit; '
        'not committed and source was restored after build.'
    ),
    'train_parameters_sha256': {
        rel: hashlib.sha256((train / rel).read_bytes()).hexdigest()
        for rel in ('Parameters_00.xml', 'Model_00.xml')
        if (train / rel).is_file()
    },
    'started_utc': datetime.now(timezone.utc).isoformat(),
}
(work / 'experiment_binary.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')

ini = train / 'Project.ini'
console_log = train / 'sync_freeze_console.log'
cmd = [str(console), '-c', str(ini), '-s', '-t', str(case['train_t']), '-x', '-S']
started = time.monotonic()
reason = 'unknown'
last = None
proc = subprocess.Popen(cmd, cwd=str(train), stdout=console_log.open('w', encoding='utf-8'), stderr=subprocess.STDOUT)
audit = train / 'TimeLearnerTrainingAudit.log'
while True:
    if audit.is_file():
        try:
            lines = audit.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            lines = []
        if lines:
            fields = {}
            for part in lines[-1].split(';'):
                if '=' in part:
                    key, value = part.split('=', 1)
                    fields[key] = value
            last = fields
            if fields.get('eol_sync') == '1':
                reason = 'sync_eol_reached'
                break
            if fields.get('failure_reason', '0') not in ('0', ''):
                reason = 'cpp_training_failure'
                break
    if proc.poll() is not None:
        reason = 'console_exited'
        break
    if time.monotonic() - started > 10 * 60 * 60:
        reason = 'wall_timeout_10h'
        break
    time.sleep(5)

if proc.poll() is None:
    proc.terminate()
    try:
        proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=30)
else:
    proc.wait()
result = {
    'case': case_name,
    'variant': variant,
    'reason': reason,
    'console_returncode': proc.returncode,
    'elapsed_wall_seconds': round(time.monotonic() - started, 3),
    'last_audit': last,
    'audit_path': str(audit),
    'console_log': str(console_log),
    'finished_utc': datetime.now(timezone.utc).isoformat(),
}
(work / 'sync_freeze_result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
