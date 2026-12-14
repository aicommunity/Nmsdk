"""Read the closed first Native216, without executing or repeating any model."""
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from xml.etree import ElementTree as ET

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
OWN = C / 'closed-native216323-source-01'
OWNER = C / 'closed-native216323-owner-01'
OUT = D / 'Reviews/closed-native216323-reading-01'
NATIVE = D / 'NativeChecks/shared-training-foundations216-3fad7436-01'
PROTOCOL = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-closed-native216-reading-v1.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', PATH=str(GIT.parent) + os.pathsep + os.environ.get('PATH', ''))
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                    '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def declaration():
    own = read(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = C / package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE / package['repository_path']),
                                   'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
    assert git(CACHE, 'show', own['root_commit'] + ':' + own['workspace_path']) == Path(__file__).read_bytes()
    assert git(CACHE, 'rev-parse', own['root_commit'] + ':Bin').decode().strip() == own['bin_commit']
    protocol = json.loads(git(CACHE / 'Bin', 'show', own['bin_commit'] + ':' + PROTOCOL))
    assert protocol['kind'] == 'axone_closed_native216_reading_protocol' and protocol['schema_version'] == 1
    assert protocol['expected_test_count'] == 216 and not protocol['runtime_execution_allowed']
    assert not protocol['native_repetition_allowed'] and not protocol['models_executed_by_reader']
    assert protocol['limits'] == dict(memory_bytes=1024**3, maximum_processes=8, maximum_wall_seconds=900)
    return own, protocol


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_closed_native216_independent_reading', finished=False, complete=False,
                 models_executed=False, native_repeated=False, full_P8_accepted=False)
    try:
        own, protocol = declaration()
        ast.parse(Path(__file__).read_bytes())
        before = {name: source_closure(SDK.parent / name) for name in
                  ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e', 'b80d969b', 'd23db61e')}
        paths = {name: NATIVE / name for name in ('result.json', 'gate-specification.json', 'source-protocol.json',
                 'source-protocol-record.json', 'native-gate/result.json', 'native-gate/native.xml',
                 'native-gate/process/result.json', 'native-gate/process/owned-process.json')}
        outer_path = D / 'Reviews' / NATIVE.name / 'result.json'
        paths['original-outer-job'] = outer_path
        records = {name: record(path) for name, path in paths.items()}
        process, identity, outer = read(paths['native-gate/process/result.json']), read(paths['native-gate/process/owned-process.json']), read(outer_path)
        for job in (process, outer):
            assert job['all_processes_closed'] and not job['descendants_terminated'] and job['validity'] == 'valid'
            assert job['execution'] == 'process_error' and job['returncode'] == 1
            assert int(job['process_times']['exit_filetime']) > int(job['process_times']['creation_filetime'])
        assert identity['pid'] == protocol['native_pid'] == 15564
        assert identity['creation_filetime'] == process['process_times']['creation_filetime'] == protocol['native_creation_filetime']
        assert process['process_times']['exit_filetime'] == protocol['native_exit_filetime']
        assert outer['process_times']['creation_filetime'] == protocol['outer_creation_filetime']
        assert process['runtime_provenance'] == 'loaded_files_captured' and process['cooperative_capture'] == 'completed'
        document, spec, recipe = read(paths['result.json']), read(paths['gate-specification.json']), read(paths['source-protocol.json'])
        original_recipe_record = read(paths['source-protocol-record.json'])
        original_recipe_path = Path(original_recipe_record['path'])
        assert record(original_recipe_path) == dict(bytes=original_recipe_record['size'], sha256=original_recipe_record['sha256'])
        assert read(original_recipe_path) == recipe
        assert recipe['compiled_root_commit'] == protocol['compiled_root'] and recipe['runtime_execution_allowed'] is True
        recipe_bin = protocol['original_recipe_bin']
        original_name = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-foundations-3fad7436-v1.json'
        assert json.loads(git(CACHE / 'Bin', 'show', recipe_bin + ':' + original_name)) == recipe
        expected = spec['expected_test_ids']
        assert len(expected) == len(set(expected)) == protocol['expected_test_count'] == 216
        assert expected == recipe['expected_test_ids']
        assert document['complete'] and document['native_checks_passed'] is False
        assert document['expected_cases'] == 216 and document['selected_test_id'] is None
        xml = paths['native-gate/native.xml']
        assert 0 < xml.stat().st_size <= protocol['maximum_xml_bytes']
        inventory = audit_junit(xml, expected, full_names=True)
        assert inventory == document['gate']['inventory'] == read(paths['native-gate/result.json'])['inventory']
        cases = list(ET.parse(xml).getroot().iter('testcase'))
        failures, families = [], Counter()
        for case in cases:
            failed = list(case.findall('failure')) + list(case.findall('error'))
            if not failed:
                continue
            name = case.get('classname') + '.' + case.get('name')
            families[case.get('classname')] += 1
            entries = []
            for item in failed[:protocol['maximum_excerpt_elements_per_failed_case']]:
                raw = ET.tostring(item, encoding='utf-8')
                text = ''.join(item.itertext())
                maximum = protocol['maximum_failure_excerpt_characters']
                entries.append(dict(kind=item.tag, message=item.get('message', '')[:maximum],
                    text_excerpt=text[:maximum], excerpt_truncated=len(text) > maximum,
                    full_element_bytes=len(raw), full_element_sha256=hashlib.sha256(raw).hexdigest()))
            failures.append(dict(test_id=name, assertion_count=len(failed), assertions=entries,
                assertion_excerpts_truncated=len(entries) < len(failed),
                full_elements_sha256=hashlib.sha256(b''.join(ET.tostring(item, encoding='utf-8') for item in failed)).hexdigest()))
        assert {row['test_id'] for row in failures} == set(inventory['failed_test_ids'])
        assert len(failures) == 23 and len(cases) - len(failures) == 193
        save(OUT / 'failure-excerpts.json', dict(kind='axone_closed_native216_bounded_failure_excerpts',
            original_xml_record=records['native-gate/native.xml'], excerpts_are_not_full_primary=True,
            failed_test_count=len(failures), failure_families=dict(families), failures=failures))
        assert records == {name: record(path) for name, path in paths.items()}
        assert before == {name: source_closure(SDK.parent / name) for name in before}
        state.update(complete=True, producer_root=own['root_commit'], original_compiled_root=protocol['compiled_root'],
            inventory=inventory, passed_count=193, failed_count=23, skipped_count=0,
            original_process=process, original_outer_job=outer, original_input_records=records,
            failure_families=dict(families), failure_excerpts=record(OUT / 'failure-excerpts.json'),
            all_seven_sdk_sources_unchanged=True, original_primary_files_unchanged=True,
            technical_reading_complete=True, original_negative_algorithm_outcome_preserved=True,
            new_algorithm_or_runtime_verified=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_closed_native216_reading_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/closed-native216323-job-01', memory_bytes=1024**3,
                         maximum_processes=8, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = read(OUT / 'verification.json')
        state['verification'] = dict(path=str(OUT / 'verification.json'), **record(OUT / 'verification.json'))
        assert natural(job) and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
