"""Seal and independently read the first closed cold10; never run it again."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'postcal-cold366-reading-source-01'
OWNER = C/'postcal-cold366-reading-owner-01'
OUT = D/'Reviews/postcal-cold366-reading-01'
NATIVE = D/'NativeChecks/postcal-cold10-11f9820c-n15-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''), GIT_NO_LAZY_FETCH='1')
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import record, read, save, git
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def worker():
    OUT.mkdir(exist_ok=False)
    result = dict(kind='axone_retained_postcal_cold10_independent_reading', complete=False,
                  models_repeated=False, model_calculate_calls=0, training_performed=False,
                  calibration_performed=False, full_P7_accepted=False, actual_cold_import_verified=False)
    try:
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for row in own['packs']:
            path = OWN/row['name']
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                imported = subprocess.run([str(GIT), '-C', str(CACHE/row['repository_path']), 'index-pack', '--stdin'],
                                          stdin=stream, capture_output=True, creationflags=0x08000000)
            assert imported.returncode == 0
        for row in own['files']:
            assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
            assert git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path']) == (OWN/row['name']).read_bytes()
        original_owner = read(C/'postcal-cold366-owner-01/result.json')
        original_job = original_owner['owned_job']
        assert original_owner['finished'] and original_job['all_processes_closed']
        assert original_job['process_times']['creation_filetime'] == '134411777659141451'
        original_source = read(C/'postcal-cold366-source-02/source.json')
        assert original_source['root_commit'] == 'd9d217d6926291d99ef010b659b5430c6e696911'
        assert original_source['bin_commit'] == own['bin_commit'] == '46d17c5729172dfb036a9b03b06499fd5dfda0bf'
        policy = read(NATIVE/'source-protocol.json')
        published = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+original_source['policy_workspace_path'])
        assert published == (C/'postcal-cold366-source-02/protocol.json').read_bytes()
        assert json.loads(published) == policy
        assert len(policy['expected_test_ids']) == len(set(policy['expected_test_ids'])) == 10
        before = source_closure(SDK)
        document = read(NATIVE/'result.json')
        process = read(NATIVE/'native-gate/process/result.json')
        identity = read(NATIVE/'native-gate/process/owned-process.json')
        assert process['all_processes_closed'] and identity['pid'] == 11712
        assert identity['creation_filetime'] == process['process_times']['creation_filetime'] == '134411778145699698'
        spec = read(NATIVE/'native-gate/specification.json')
        assert spec['expected_test_ids'] == policy['expected_test_ids'] and spec['maximum_wall_seconds'] == 3600
        assert spec['process_limits'] == dict(memory_bytes=2*1024**3, maximum_processes=8) and spec['cooperative_runtime_capture']
        inventory = audit_junit(NATIVE/'native-gate/native.xml', policy['expected_test_ids'], full_names=True)
        assert inventory == document['gate']['inventory'] == read(NATIVE/'native-gate/result.json')['inventory']
        rows = []
        for model in policy['case_ids']:
            path = NATIVE/'native-gate/native/AxoneRetainedPostCalColdImport'/model/'study.json'
            row = dict(model_id=model, study_present=path.exists(), actual_cold_import_verified=False)
            if path.exists():
                study = read(path)
                assert study['id'] == model and study['model_calculate_calls'] == 0
                assert not study['training_performed'] and not study['calibration_performed'] and not study['full_P7_accepted']
                row.update(complete=study['complete'], failure=study.get('failure'), study_record=record(path))
                if study['complete']:
                    assert all(study[key] is True for key in ('actual_cold_import_verified', 'reset_idempotent', 'persistent_identity_equal'))
                    assert study['classifier_accepted_before_test'] is False
                    assert study['original_p6_native_execution_verified'] is False and study['original_p6_complete_test_attested'] is False
                    from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_lineage import load
                    codec_path = SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py'
                    codec = load('postcal_cold366_payload_codec', codec_path)
                    artifacts = {entry['path'].removesuffix('.zlib'): entry for entry in study['artifacts']}
                    def payload(name): return json.loads(codec.payload(path.parent, artifacts[name]))
                    parent = payload('parent-evaluation-archive.json')
                    exported = payload('reexported-archive.json')
                    reset = payload('reset-readout.json')
                    assert parent['physical_identity'] == exported['physical_identity']
                    assert parent['graph']['identity'] == exported['graph']['identity']
                    assert exported['training_attested'] is False and exported['dynamic_checkpoint'] is False and reset['time'] == 0
                    row['actual_cold_import_verified'] = True
            rows.append(row)
        spec_module = importlib.util.spec_from_file_location('postcal_cold366_sealer', OWN/'Seal-Server15Attempt.py')
        seal = importlib.util.module_from_spec(spec_module)
        spec_module.loader.exec_module(seal)
        args = dict(data_root=D, archive_id=policy['archive_id'], maximum_bytes=policy['maximum_primary_bytes'], maximum_files=1000000)
        pointer_path = D/'Seals'/NATIVE.name/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():
                seal.seal(SimpleNamespace(**args, attempt=NATIVE, role='native', seal_id=NATIVE.name))
            seal.verify(SimpleNamespace(**args, verify_pointer=pointer_path))
        pointer = read(pointer_path)
        claim = read(NATIVE/'first-native-claim.json')
        ticket = claim['capacity_admission']['ticket']
        assert record(C/'postcal-cold366-first-native-claim.json') == record(NATIVE/'first-native-claim.json')
        pool = DiskCapacity(ticket['registry_directory'])
        settlement = pool.commit_closed(ticket['token'], pointer['total_bytes'], pointer)
        assert not settlement['exceeded_reservation'] and not settlement['over_capacity']
        assert source_closure(SDK) == before
        with redirect_stdout(io.StringIO()): seal.verify(SimpleNamespace(**args, verify_pointer=pointer_path))
        actual = (natural(original_job) and document['native_checks_passed'] is True
                  and process['validity'] == 'valid' and process['runtime_provenance'] == 'loaded_files_captured'
                  and process['cooperative_capture'] == 'completed' and not process['descendants_terminated']
                  and inventory['assertion_status'] == 'passed' and all(row['actual_cold_import_verified'] for row in rows))
        result.update(complete=True, producer_root=own['root_commit'], inventory=inventory, cases=rows,
                      actual_cold_import_verified=actual, original_owner=original_owner,
                      native_pointer=dict(path=str(pointer_path), **record(pointer_path)),
                      capacity_settlement=settlement, full_seal_verified_before_and_after=True,
                      original_p6_uncertainty_preserved=True, base_sdk_unchanged=True)
    except Exception:
        result['error'] = traceback.format_exc()
    result['finished'] = True
    save(OUT/'verification.json', result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_postcal_cold10_independent_reading_owner', complete=False, models_repeated=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/'Reviews/postcal-cold366-reading-job-01', memory_bytes=1024**3,
                         maximum_processes=8, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
        state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
