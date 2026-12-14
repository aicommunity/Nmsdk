"""Run the declared 25 native P6 admission checks after the prepared build closes."""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

CTL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT = '3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
BUILDER = '6e007140ef20ebb5080880b306578474186938f0'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise RuntimeError('p6_after_build_'+reason)


def read(path):
    return json.loads(Path(path).read_bytes())


def build_ready():
    """All three terminal records must exist; partial writes mean keep waiting."""
    try:
        controller = read(CTL/'p6-prepared-build-196-01/controller/result.json')
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    need(controller.get('kind') == 'axone_prepared_p6_build_controller' and
         controller.get('root_commit') == ROOT and controller.get('producer_root') == BUILDER,
         'exact_builder_required')
    if controller.get('finished') is not True:
        return False
    need(controller.get('complete') is True and controller.get('phase') == 'sdk_built_25_cpp_admission_pending' and
         type(controller.get('build_returncode')) is int and controller['build_returncode'] == 0,
         'build_failed_no_admission')
    try:
        job = read(CTL/'p6-prepared-build-196-01/owned-worker.json')
        build = read(CTL/'p6-retained-build-3b311fbe-01/state.json')
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    need(job.get('execution') == 'completed' and job.get('validity') == 'valid' and
         type(job.get('returncode')) is int and job['returncode'] == 0 and
         job.get('all_processes_closed') is True and job.get('descendants_terminated') is False,
         'builder_job_must_close_naturally')
    need(build.get('kind') == 'axone_retained_p6_sdk_stage' and build.get('stage') == 'Build' and
         build.get('root_commit') == ROOT and build.get('finished') is True and build.get('complete') is True and
         build.get('full_sdk_compiled') is True and not build.get('error'), 'full_build_proof_required')
    return not (DATA/'Locks/native-worker.lock.group-active.json').exists()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--producer-root', required=True)
    a = p.parse_args()
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    sys.dont_write_bytecode = True
    sdk = Path(r'C:\Projects\nmsdk-axone-sdks\3b311fbe')
    sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_lineage as h
    raw = subprocess.check_output([GIT, '-C', r'C:\Projects\nmsdk-axone-timelearner', 'show',
        a.producer_root+':'+h.SCRIPTS+Path(__file__).name], creationflags=0x08000000)
    need(Path(__file__).read_bytes().replace(b'\r\n', b'\n') == raw, 'published_controller_required')
    out = a.output.resolve()
    need(out.is_relative_to(CTL) and not out.exists(), 'fresh_controller_required')
    out.mkdir(parents=True)
    state = dict(kind='axone_p6_after_build_admission_controller', schema_version=1,
                 root_commit=ROOT, producer_root=a.producer_root, finished=False, complete=False,
                 phase='waiting_for_natural_build_closure', main_p6_executed=False, training_performed=False)
    def save():
        (out/'result.json').write_text(json.dumps(state, indent=2)+'\n')
    save()
    try:
        while not build_ready():
            time.sleep(10)
        protocol = sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-axone-evaluation-admission-v5.json'
        recipe = read(protocol)
        need(recipe['kind'] == 'axone_main_evaluation_admission_v5_contract' and
             len(recipe['expected_test_ids']) == len(set(recipe['expected_test_ids'])) == 25,
             'exact_declared_25_tests_required')
        attempt = DATA/'NativeChecks/p6-main-admission-3b311fbe-01'
        need(not attempt.exists(), 'existing_admission_must_not_be_replayed')
        runtime = DATA/'Runtime/3b311fbe-release-01'
        cache = Path(r'C:\Projects\nmsdk-axone-builds\3b311fbe-release-01\CMakeCache.txt')
        args = ['--source-root', str(sdk), '--runtime', str(runtime), '--cache', str(cache),
                '--protocol', str(protocol), '--data-root', str(DATA), '--output', str(attempt),
                '--archive-id', h.ARCHIVE, '--expected-root-commit', ROOT,
                '--wall-seconds', '1800', '--memory-bytes', str(2*1024**3)]
        state['phase'] = 'native_25_admission'; save()
        with OwnedWorker(python=sys.executable, entry=sdk/h.SCRIPTS/'Run-Server15NativeGate.py',
                arguments=args, output=DATA/'Reviews/p6-main-admission-3b311fbe-01',
                memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=2100) as worker:
            closed = worker.wait()
        state['gate_owned_job'] = closed; save()
        need(closed['returncode'] == 0 and closed['all_processes_closed'] is True and
             closed['descendants_terminated'] is False, 'native_gate_failed_no_retry')
        result = read(attempt/'result.json')
        need(result.get('complete') is True and result.get('native_checks_passed') is True and
             result.get('expected_cases') == 25, 'actual_25_admission_required')
        seal = h.load('p6_admission_archive', sdk/h.SCRIPTS/'Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA, archive_id=h.ARCHIVE, attempt=attempt, role='native',
                seal_id=attempt.name, maximum_bytes=256*1024**2, maximum_files=1000))
        pointer = DATA/'Seals'/attempt.name/'pointer.archive.json'
        value = h.verified_pointer(DATA, pointer, seal, True)
        state.update(complete=True, phase='25_cpp_admission_complete_main_p6_pending',
                     native_checks_passed=25, pointer=str(pointer), manifest_sha256=value['manifest']['sha256'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save()
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
