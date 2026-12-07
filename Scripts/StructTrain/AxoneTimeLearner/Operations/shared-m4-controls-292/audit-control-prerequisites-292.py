"""Bounded read-only dependency/quota audit after preflight refusal; no reruns."""
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'shared-m4-controls292-audit-source-01'
OWNER = C / 'shared-m4-controls292-audit-owner-01'
REVIEW = D / 'Reviews/shared-m4-controls292-audit-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path); assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f: return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode(); assert len(raw) <= 1024**2
    with Path(path).open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())


def canonical_record(path):
    digest = hashlib.sha256(); size = 0; carry = b''
    with path.open('rb') as f:
        while raw := f.read(1024**2):
            raw = carry + raw; carry = b''
            if raw.endswith(b'\r'): raw, carry = raw[:-1], b'\r'
            normalized = raw.replace(b'\r\n', b'\n'); size += len(normalized); digest.update(normalized)
        size += len(carry); digest.update(carry)
    return dict(canonical_lf_bytes=size, canonical_lf_sha256=digest.hexdigest())


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_control_readonly_prerequisite_audit', finished=False, complete=False,
        models_executed=False, tests_repeated=False, original_owner_promoted=False, reservations_released=False,
        registry_or_frozen_sources_changed=False, runtime_execution_ready=False)
    try:
        declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
        package = declaration['pack']; path = C / package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as f:
            result = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=f, capture_output=True, creationflags=0x08000000)
        assert result.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show', declaration['root_commit'] + ':' + declaration['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        original_path = C / 'shared-m4-controls292-source-owner-01/result.json'; original = read(original_path)
        source_proof_path = D / 'Reviews/shared-m4-controls292-source-01/verification.json'; proof = read(source_proof_path)
        job = original['owned_job']
        assert original['finished'] and not original['complete'] and job['all_processes_closed'] and job['returncode'] == 1 and not job['descendants_terminated']
        assert (proof['finished'] and not proof['complete'] and 'control_quantity_capacity' in proof['error'] and
            proof['source_tests'] == dict(tests_run=12, failures=0, errors=0, skipped=0))
        before = source_closure(SDK)
        protocol_path = SDK / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-m4-observer-control-v3.json'
        protocol = read(protocol_path); records = protocol['source_records']; assert len(records) <= 10000
        missing, mismatches = [], []; total = 0
        for row in records:
            name = row['workspace_path']; path = (SDK / name).resolve()
            assert path.is_relative_to(SDK.resolve())
            if not path.is_file(): missing.append(name); continue
            total += path.stat().st_size; assert total <= 1024**3 and path.stat().st_size <= 256 * 1024**2
            actual = canonical_record(path)
            if actual != {k: row[k] for k in ('canonical_lf_bytes', 'canonical_lf_sha256')}:
                mismatches.append(dict(workspace_path=name, declared={k: row[k] for k in ('canonical_lf_bytes', 'canonical_lf_sha256')}, actual=actual))
        policy = protocol['capacity_policy']; registry = Path(policy['registry_directory'])
        capability_path = registry / 'capability.json'; capability = read(capability_path)
        assert record(capability_path) == policy['capability_record']
        database = registry / 'capacity.sqlite3'
        with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as db:
            db.row_factory = sqlite3.Row
            rows = [dict(r) for r in db.execute('SELECT attempt_id,case_id,root_commit,requested,actual,state FROM allocations ORDER BY created_utc')]
        reserved = sum(r['requested'] for r in rows if r['state'] == 'reserved')
        committed = sum(r['actual'] for r in rows if r['state'] == 'committed')
        assert len(rows) <= 1000 and source_closure(SDK) == before
        state.update(complete=True, producer_root=declaration['root_commit'], original_owner=dict(path=str(original_path), **record(original_path)),
            original_12_tests=proof['source_tests'], original_refusal=dict(path=str(source_proof_path), **record(source_proof_path)),
            protocol=dict(path=str(protocol_path), **record(protocol_path)), source_records=len(records), inspected_raw_bytes=total,
            missing_count=len(missing), missing_examples=missing[:128], mismatch_count=len(mismatches), mismatch_examples=mismatches[:128],
            control_protocol_refresh_required=bool(missing or mismatches),
            all_dependency_details_retained=(len(missing) <= 128 and len(mismatches) <= 128),
            capacity=dict(capability_bytes=capability['capacity_bytes'], reserved_bytes=reserved, committed_bytes=committed,
                available_bytes=capability['capacity_bytes']-reserved-committed, required_new_control_bytes=35*1024**3+256*1024**2,
                allocations=rows), compiled_source_unchanged=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(kind='axone_shared_m4_control_prerequisite_audit_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D / 'Reviews/shared-m4-controls292-audit-job-01',
            memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=1800) as owned: job = owned.wait()
        state['owned_job'] = job; path = REVIEW / 'verification.json'; proof = read(path)
        state['verification'] = dict(path=str(path), **record(path))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete']; state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
