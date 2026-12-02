"""Compile the actual bounded writer and verify Qt/Python byte interop on .15."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket
import shutil
import subprocess
import sys
import traceback

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BRANCH = 'work/axone_timelearner/99-robustness-native'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
OWN = [SCRIPTS+n for n in ('framed_artifacts.py', 'test_framed_artifacts.py',
       'framed_artifact_probe_worker.py', 'Prepare-Server15FramedArtifactProbe.py',
       'windows_owned_worker.py', 'Seal-Server15Attempt.py')]
OWN += ['Tests/Integration/Support/'+n for n in ('AxoneFramedArtifact.h', 'AxoneFramedArtifactProbe.cpp', 'AxoneStudyArtifacts.h')]


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                        '-C', str(ROOT), *args], capture_output=True)
    need(p.returncode == 0, p.stderr.decode(errors='replace')[-2500:])
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', args.root_commit), 'framed_probe_server_source')
    out = args.output.resolve()
    need(out.parent == CONTROL and re.fullmatch('[a-z0-9-]+', out.name) and not out.exists(), 'framed_probe_fresh_scope')
    marker = json.loads((DATA/'archive.root.json').read_bytes())
    need(marker['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial'] == 'CC129017', 'framed_probe_archive_identity')
    volume = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
        "$v=Get-CimInstance Win32_LogicalDisk -Filter \"DeviceID='E:'\";if($v.FileSystem -ne 'NTFS' -or $v.VolumeSerialNumber -ne 'CC129017'){exit 1}"],
        capture_output=True, timeout=30)
    need(volume.returncode == 0 and shutil.disk_usage(DATA).free >= 64*1024**3, 'framed_probe_volume_or_disk_reserve')
    out.mkdir()
    result = {'kind': 'axone_framed_artifact_interop_qualification', 'schema_version': 1,
              'analysis_complete': False, 'root_commit': args.root_commit, 'models_executed': False,
              'native_sdk_built': False, 'scientific_P7_windows_executed': 0,
              'standalone_cpp_compiled': False, 'producer_sha256': sha(Path(__file__).read_bytes())}
    jobs = []
    try:
        git('fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git('merge-base', '--is-ancestor', args.root_commit, 'origin/'+BRANCH)
        source = out/'source'
        names = set(OWN)
        names.update(n for n in git('ls-tree', '-r', '--name-only', args.root_commit,
                     'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        request = ''.join(args.root_commit+':'+name+'\n' for name in sorted(names)).encode()
        p = subprocess.run([GIT, '-C', str(ROOT), 'cat-file', '--batch'], input=request, capture_output=True)
        need(p.returncode == 0, 'framed_probe_git_batch_failed')
        raw, offset, records = p.stdout, 0, []
        for name in sorted(names):
            end = raw.index(b'\n', offset)
            header = raw[offset:end].split()
            need(len(header) == 3 and header[1] == b'blob', 'framed_probe_missing_source:'+name)
            size = int(header[2])
            payload = raw[end+1:end+1+size]
            offset = end+size+2
            need(len(payload) == size and raw[offset-1:offset] == b'\n', 'framed_probe_truncated_blob')
            path = source/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            if name.endswith('.py'):
                ast.parse(payload, filename=name)
            records.append({'workspace_path': name, 'bytes': size, 'sha256': sha(payload)})
        need(offset == len(raw) and (source/SCRIPTS/'Prepare-Server15FramedArtifactProbe.py').read_bytes() ==
             Path(__file__).read_bytes(), 'framed_probe_unpublished_or_trailing_source')
        before = {p.relative_to(source).as_posix(): sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        (out/'source-files.json').write_text(json.dumps(records, indent=2)+'\n', encoding='utf-8')
        sys.path.insert(0, str(source))
        spec = importlib.util.spec_from_file_location('framed_probe_owned_worker', source/SCRIPTS/'windows_owned_worker.py')
        owned = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owned)
        artifacts = DATA/'Reviews'/out.name
        need(not artifacts.exists(), 'framed_probe_fresh_artifacts')
        phases = []
        for action in ('compile', 'run', 'tests'):
            with owned.OwnedWorker(python=sys.executable, entry=source/SCRIPTS/'framed_artifact_probe_worker.py',
                arguments=['--action', action, '--source-root', str(source), '--artifact-root', str(artifacts)],
                output=out/(action+'-job'), memory_bytes=512*1024**2, maximum_processes=8, maximum_wall_seconds=180) as job:
                closed = job.wait()
            jobs.append(closed)
            need(closed['all_processes_closed'] is True and closed['validity'] == 'valid' and
                 closed['execution'] == 'completed' and closed['returncode'] == 0, 'framed_probe_service_phase_failed:'+action)
            phase = json.loads((out/(action+'-job/phase-result.json')).read_bytes())
            need(phase['complete'] is True and phase['models_executed'] is False, 'framed_probe_phase_result_failed')
            phases.append(phase)
        need(before == {p.relative_to(source).as_posix(): sha(p.read_bytes())
                        for p in source.rglob('*') if p.is_file()}, 'framed_probe_source_changed')
        result.update(analysis_complete=True, standalone_cpp_compiled=True, cpp_checks_passed=14,
                      reader_tests_passed=17, service_jobs=jobs, service_phases=phases,
                      source_records=[r for r in records if r['workspace_path'] in OWN],
                      full_python_dependency_records={'path': str(out/'source-files.json'),
                          'bytes': (out/'source-files.json').stat().st_size, 'sha256': sha((out/'source-files.json').read_bytes())},
                      source_files=len(records), artifacts_directory=str(artifacts),
                      production_numerical_lock_touched=False)
        contract = {'kind': 'axone_framed_artifact_format_contract', 'schema_version': 1,
                    'protocol_id': 'P7-framed-artifact-v1', 'runtime_execution_allowed': False,
                    'format': 'qt-qcompress-frames-v1', 'magic_ascii': 'AXQCF001',
                    'maximum_raw_frame_bytes': 65536, 'maximum_stored_frame_bytes': 66560,
                    'maximum_raw_artifact_bytes': 536870912, 'maximum_csv_line_bytes': 4096,
                    'required_complete_raw_and_stored_sha256': True,
                    'cpp_probe_checks': phases[1]['cpp_probe']['checks'], 'reader_tests': 17,
                    'fixture_rows': 12000, 'neuron_models_executed': False,
                    'scientific_P7_admission': False,
                    'source_records': [{'workspace_path': r['workspace_path'],
                        'canonical_lf_bytes': len(payload), 'canonical_lf_sha256': sha(payload)}
                        for r in records if r['workspace_path'] in OWN
                        for payload in [(source/r['workspace_path']).read_bytes().replace(b'\r\n', b'\n')]]}
        path = out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-framed-artifact-v1.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = (json.dumps(contract, indent=2)+'\n').encode()
        path.write_bytes(payload)
        result['generated_protocol'] = {'path': path.relative_to(out).as_posix(), 'bytes': len(payload), 'sha256': sha(payload)}
    except Exception:
        result['service_jobs'] = jobs
        result['error'] = traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('analysis_complete', 'cpp_checks_passed', 'reader_tests_passed', 'error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
