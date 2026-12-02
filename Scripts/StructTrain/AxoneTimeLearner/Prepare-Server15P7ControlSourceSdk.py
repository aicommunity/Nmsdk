"""Prepare the qualified P7 control SDK; no CMake or model execution."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from datetime import datetime, timezone

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\e474f3a4-source-01')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SETUP = DATA/'Setup/prepare-e474f3a4-P7-control-source-01'
QUALIFICATION = CONTROL/'p7-control-aggregate-source-03/result.json'
OWNER = DATA/'Reviews/p7-control-aggregate-source-owner-03/result.json'
POINTER = DATA/'Seals/robustness-control-aggregate-e474f3a4-source-01/pointer.archive.json'
EXPECTED = 'e474f3a4c8d6be174198cde08842414fe2dd230c'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv, timeout):
    p = subprocess.run(argv, capture_output=True, timeout=timeout)
    need(p.returncode == 0, (argv[0], p.returncode, p.stderr[-3000:]))
    return p.stdout, p.stderr


def main():
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    sys.dont_write_bytecode = True
    need(not SDK.exists() and not SETUP.exists(), 'fresh_source_sdk_required')
    qualification_hash = digest(QUALIFICATION)
    qualified = json.loads(QUALIFICATION.read_bytes())
    need(qualified['root_commit'] == EXPECTED and qualified['analysis_complete'] is True and
         qualified['unit_tests_passed'] == 283 and len(qualified['source_records']) == 1217,
         'qualified_engineering_source_required')
    owner_hash, pointer_hash = digest(OWNER), digest(POINTER)
    owner = json.loads(OWNER.read_bytes())
    need(owner['all_processes_closed'] is True and owner['returncode'] == 0 and
         owner['validity'] == 'valid' and owner['execution'] == 'completed' and
         not owner['descendants_terminated'], 'qualified_source_owner_not_closed')
    sealer = QUALIFICATION.parent/'source/Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
    verified, _ = run([sys.executable, '-I', '-S', '-B', str(sealer),
        '--data-root', str(DATA), '--archive-id', '7d37d9df-beda-4bdd-9cc2-7068e364f154',
        '--verify-pointer', str(POINTER)], 180)
    need(json.loads(verified)['verified'] is True, 'qualified_source_archive_not_verified')
    pointer = json.loads(POINTER.read_bytes())
    archived = DATA/pointer['attempt_relative']
    need((archived/'result.json').read_bytes() == QUALIFICATION.read_bytes() and
         (archived/'owned-service-job/result.json').read_bytes() == OWNER.read_bytes(),
         'qualified_live_and_archived_results_differ')
    wrapper = Path(__file__).with_name('Initialize-Server15P7ControlSourceSdk.ps1')
    wrapper_hash = digest(wrapper)
    process = subprocess.run(['powershell.exe', '-NoLogo', '-NoProfile', '-NonInteractive',
                              '-ExecutionPolicy', 'Bypass', '-File', str(wrapper)],
                             capture_output=True, timeout=3300)
    if SETUP.exists():
        (SETUP/'wrapper.stdout.log').write_bytes(process.stdout)
        (SETUP/'wrapper.stderr.log').write_bytes(process.stderr)
    need(process.returncode == 0, ('initializer_failed', process.returncode, process.stderr[-3000:]))
    initialization = json.loads((SETUP/'initialization.json').read_bytes())
    need(initialization['completed'] is True and initialization['root_commit'] == EXPECTED,
         'source_initialization_incomplete')
    os.environ['PATH'] = str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    sys.path.insert(0, str(SDK))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure = source_closure(SDK)
    need(closure['root']['head'] == EXPECTED, 'wrong_source_root')
    mismatches = []
    for row in qualified['source_records']:
        path = SDK/row['workspace_path']
        if not path.is_file() or path.stat().st_size != row['bytes'] or digest(path) != row['sha256']:
            mismatches.append(row['workspace_path'])
    need(not mismatches, 'qualified_source_bytes_differ:'+repr(mismatches[:10]))
    submodules, _ = run([GIT, '-C', str(SDK), 'submodule', 'status', '--recursive'], 180)
    need(submodules and all(line.startswith(b' ') for line in submodules.splitlines()),
         'recursive_submodule_pin_mismatch')
    (SETUP/'recursive-submodules.txt').write_bytes(submodules)
    helps = []
    for name in ['bind_robustness_batches.py', 'robustness_runtime_projection.py',
                 'run_robustness_engineering_pipeline.py',
                 'run_robustness_control_controller.py', 'run_robustness_control_slot.py',
                 'Analyze-Server15RobustnessWindowControl.py',
                 'run_robustness_control_aggregate.py',
                 'Analyze-Server15RobustnessControlAggregate.py']:
        entry = SDK/'Scripts/StructTrain/AxoneTimeLearner'/name
        out, err = run([sys.executable, '-I', '-S', '-B', str(entry), '--help'], 60)
        need(b'usage:' in out, 'missing_cli_usage:'+name)
        (SETUP/(name+'.help.stdout.txt')).write_bytes(out)
        (SETUP/(name+'.help.stderr.txt')).write_bytes(err)
        helps.append({'script': name, 'returncode': 0, 'stdout_bytes': len(out),
                      'stdout_sha256': hashlib.sha256(out).hexdigest()})
    need(source_closure(SDK) == closure, 'source_changed_during_verification')
    need(digest(QUALIFICATION) == qualification_hash and digest(wrapper) == wrapper_hash and
         digest(OWNER) == owner_hash and digest(POINTER) == pointer_hash,
         'qualification_or_wrapper_changed')
    missing_index = not (SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-batches-v1/index.json').exists()
    need(missing_index and not (SDK/'CMakeCache.txt').exists(), 'unexpected_runtime_or_build')
    result = {'kind': 'axone_P7_control_source_sdk_verification', 'schema_version': 1,
              'analysis_complete': True, 'verified_utc': datetime.now(timezone.utc).isoformat(),
              'root_commit': EXPECTED, 'source_sdk': str(SDK), 'source_closure': closure,
              'qualified_source_records_verified': len(qualified['source_records']),
              'qualification_sha256': qualification_hash, 'wrapper_sha256': wrapper_hash,
              'qualification_owner_sha256': owner_hash, 'qualification_pointer_sha256': pointer_hash,
              'qualification_archive_manifest_sha256': pointer['manifest']['sha256'],
              'producer_sha256': digest(Path(__file__)), 'cli_help_checks': helps,
              'runtime_index_absent': missing_index, 'models_executed': False,
              'build_started': False, 'real_P6_parent_admitted': False,
              'scientific_matrix_complete': False}
    with (SETUP/'source-sdk-verification.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
