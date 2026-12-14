"""Run one new frozen P6 numeric reader; retain every original Native and reader."""
import argparse
import ast
from contextlib import redirect_stdout
import copy
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
import uuid

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'retained-reader312-source-01'
OWNER = C / 'retained-reader312-owner-01'
OUT = D / 'Reviews/retained-reader312-reanalysis-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
CONFIG = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/retained-reader-103-closure-v1/diagnostic-contract.json'
NEW_ANALYSIS = 'peer-main-b80d969b-103-01-analysis-closure312-01'
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import outcome_scope


def small(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def checked_reference(row):
    path = Path(row['path'])
    assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
    return path


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_reader312_reanalysis', finished=False, complete=False,
                 models_executed=False, training_repeated=False, native_repeated=False,
                 original_reader_promoted=False, original_reservation_released=False,
                 active_queue_modified=False, full_P6_accepted=False)
    try:
        own = small(OWN / 'source.json')
        assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = C / package['name']
            assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
            repo = CACHE / package['repository_path']
            with path.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(repo), 'index-pack', '--stdin'],
                    stdin=stream, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        raw = git(CACHE, 'show', own['root_commit'] + ':' + own['workspace_path'])
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        assert git(CACHE, 'rev-parse', own['root_commit'] + ':Bin').decode().strip() == own['bin_commit']
        raw = git(CACHE / 'Bin', 'show', own['bin_commit'] + ':' + CONFIG)
        config = json.loads(raw)
        assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == own['config_record']
        save(OUT / 'diagnostic-contract.json', config)
        assert config['kind'] == 'axone_retained_numeric_reader_reanalysis' and config['schema_version'] == 1
        assert config['numeric_analysis_allowed'] is True and config['native_execution_allowed'] is False
        assert config['training_allowed'] is False and config['new_analysis'] == NEW_ANALYSIS
        assert config['case_id'] == 'axone_span200_c25pf_rs_hetero_s09_b2048'
        assert config['original_native_attempt'] == 'peer-main-b80d969b-103-01'
        assert config['original_analysis'] == 'peer-main-b80d969b-103-01-analysis-queue250-01'
        assert config['maximum_analysis_bytes'] == 64*1024**2
        assert config['reader_limits'] == dict(memory_bytes=2*1024**3, maximum_processes=8, maximum_wall_seconds=14400)
        assert config['owner_limits'] == dict(memory_bytes=3*1024**3, maximum_processes=32, maximum_wall_seconds=15000)
        assert config['original_nine_readers_reused'] is True and config['original_negative_worker_verdict_preserved'] is True
        assert config['original_analysis_reservation_released'] is False and config['active_queue_mutation_allowed'] is False
        audit_path = checked_reference(config['retained_audit'])
        audit = small(audit_path)
        audit_owner = small(checked_reference(config['retained_audit_owner']))
        assert audit['finished'] and audit['complete'] and audit['new_independent_reader_required']
        assert audit_owner['finished'] and audit_owner['complete'] and natural(audit_owner['owned_job'])
        assert not audit['historical_natural_closure_proven']
        inputs = audit['immutable_inputs']
        for row in inputs.values():
            checked_reference(row)
        old_group = small(inputs['finalizer']['path'])
        old_analysis = small(inputs['analysis']['path'])
        old_row = next(row for row in old_group['cases'] if row['case_id'] == config['case_id'])
        assert old_row['reader_complete'] is False and sum(row['reader_complete'] is True for row in old_group['cases']) == 9
        native_pointer = checked_reference(inputs['native_pointer'])
        before = source_closure(SDK)
        assert before['root']['head'] == config['compiled_root_commit'] == 'b80d969ba8fdd93227673bb6a48047aa28b70c42'
        archive_path = SDK / 'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
        spec = importlib.util.spec_from_file_location('retained312_frozen_seal', archive_path)
        seal = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seal)
        archive_id = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
        with redirect_stdout(io.StringIO()):
            seal.verify(argparse.Namespace(data_root=D, archive_id=archive_id, verify_pointer=native_pointer,
                maximum_bytes=32*1024**3, maximum_files=30000))
        registry = Path(config['capacity_registry'])
        assert registry == C / 'peer-main-primary-capacity-v1'
        assert record(registry / 'capability.json') == config['capacity_capability_record']
        pool = DiskCapacity(registry)
        assert pool.capability['storage_id'] == archive_id and pool.capability['volume_serial'] == 'CC129017'
        assert Path(pool.capability['disk_root']).resolve() == D
        analysis = D / 'Experiments' / NEW_ANALYSIS
        pointer = D / 'Seals' / NEW_ANALYSIS / 'pointer.archive.json'
        assert not analysis.exists() and not pointer.exists()
        assert shutil.disk_usage(D).free >= 64*1024**3 + config['maximum_analysis_bytes']
        api = _Windows()
        memory = api.Memory()
        memory.length = ctypes.sizeof(memory)
        api.check(api.memory_status(ctypes.byref(memory)))
        assert memory.available_physical >= 4*1024**3
        ticket = pool.reserve(NEW_ANALYSIS, config['case_id'] + '_reader', config['compiled_root_commit'],
            config['maximum_analysis_bytes'], uuid.uuid4().hex, purpose='analysis')
        state['capacity_ticket'] = dict(path=str(ticket), **record(ticket))
        save(OUT / 'started.json', dict(state, producer_root=own['root_commit']))
        arguments = ['--data-root', str(D), '--gate-pointer', str(native_pointer), '--archive-adapter', str(archive_path),
                     '--archive-adapter-sha256', record(archive_path)['sha256'], '--output', str(analysis)]
        with OwnedWorker(python=sys.executable,
                entry=SDK / 'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15MainEvaluation.py', arguments=arguments,
                output=D / 'Reviews' / (NEW_ANALYSIS + '-job'), memory_bytes=2*1024**3,
                maximum_processes=8, maximum_wall_seconds=14400) as owned:
            job = owned.wait()
        state['reader_owned_job'] = job
        assert natural(job), 'new_reader_not_naturally_closed_no_implicit_retry'
        with redirect_stdout(io.StringIO()):
            seal.seal(argparse.Namespace(data_root=D, archive_id=archive_id, attempt=analysis, seal_id=NEW_ANALYSIS,
                role='analysis', maximum_bytes=config['maximum_analysis_bytes'], maximum_files=30000))
            seal.verify(argparse.Namespace(data_root=D, archive_id=archive_id, verify_pointer=pointer,
                maximum_bytes=config['maximum_analysis_bytes'], maximum_files=30000))
        proof = small(pointer)
        state['analysis_capacity_commit'] = pool.commit_analysis_closed(small(ticket)['token'], proof, job)
        actual = small(analysis / 'result.json')
        assert actual['analysis_complete'] is True and actual['native_execution_verified'] is True
        assert actual['case_id'] == config['case_id']
        assert actual['native_manifest_sha256'] == small(native_pointer)['manifest']['sha256']
        outcome_scope(actual)
        keys = ('actual_windows', 'actual_samples', 'classifier_accepted_before_test', 'diagnostic_evaluation',
                'independent_counts', 'historical_counts', 'native_manifest_sha256')
        assert all(actual[key] == old_analysis[key] for key in keys), 'reanalysis_outcome_changed'
        derived = copy.deepcopy(old_group)
        row = next(item for item in derived['cases'] if item['case_id'] == config['case_id'])
        row['original_reader_owned_job'] = row['reader_owned_job']
        row['original_reading_error'] = row.pop('reading_error')
        row.update(reader_complete=True, reader_owned_job=job,
            analysis_capacity_commit=state['analysis_capacity_commit'],
            analysis_pointer=dict(archive_relative=pointer.relative_to(D).as_posix(), **record(pointer)))
        row.update({key: actual[key] for key in keys if key != 'native_manifest_sha256'})
        derived.update(complete=True, metadata_producer_root=own['root_commit'],
            phase='retained_single_reader_reanalysis_closed', original_finalizer_record=inputs['finalizer'],
            active_queue_modified=False, original_negative_reader_preserved=True)
        save(OUT / 'derived-group-result.json', derived)
        assert source_closure(SDK) == before
        for value in inputs.values():
            checked_reference(value)
        state.update(complete=True, producer_root=own['root_commit'],
            new_analysis_pointer=dict(path=str(pointer), **record(pointer)),
            derived_group_result=dict(path=str(OUT / 'derived-group-result.json'), **record(OUT / 'derived-group-result.json')),
            old_nine_readers_retained=True, unchanged_numeric_outcomes=True,
            source_unchanged=True, safe_metadata_queue_admission_still_required=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = small(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_reader312_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=D / 'Reviews/retained-reader312-owner-job-01', memory_bytes=3*1024**3,
                maximum_processes=32, maximum_wall_seconds=15000) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT / 'verification.json'), **record(OUT / 'verification.json'))
        assert natural(job) and small(OUT / 'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
