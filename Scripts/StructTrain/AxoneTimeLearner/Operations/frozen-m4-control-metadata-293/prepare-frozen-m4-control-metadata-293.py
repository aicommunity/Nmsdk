"""Bounded preparation of a fresh external recipe; no neural execution."""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib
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
import unittest
from types import SimpleNamespace

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'frozen-m4-control293-source-01'
OWNER = C / 'frozen-m4-control293-owner-01'
REVIEW = D / 'Reviews/frozen-m4-control293-source-01'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path[:0] = [str(SDK), str(SDK / SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity


def read(path):
    path = Path(path); assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f: return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode(); assert len(raw) <= 1024**2
    with Path(path).open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module); return module


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_frozen_m4_external_metadata_preparation', finished=False, complete=False,
        models_executed=False, compiler_repeated=False, previous_tests_repeated=False,
        runtime_execution_allowed=False, old_reservations_released=False, old_sdk_files_changed=False,
        external_dispatcher_qualified=False, physical_1plus10_qualified=False, full_P8_accepted=False)
    try:
        declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
        package = declaration['pack']; path = C / package['name']; assert record(path) == {k: package[k] for k in ('bytes','sha256')}
        with path.open('rb') as f:
            result = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=f, capture_output=True, creationflags=0x08000000)
        assert result.returncode == 0
        before = {n: source_closure(SDK.parent / n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        source = REVIEW / 'source'; rows = []
        for name in declaration['files']:
            raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show', declaration['root_commit']+':'+name], creationflags=0x08000000)
            ast.parse(raw, filename=name)
            target = source / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            rows.append(dict(workspace_path=name, **record(target)))
        assert (source / declaration['workspace_path']).read_bytes() == Path(__file__).read_bytes()
        scripts = source / SCRIPTS; sys.path.insert(0, str(scripts))
        h = importlib.import_module('frozen_m4_control_metadata')
        assert Path(h.__file__).resolve() == (scripts / 'frozen_m4_control_metadata.py').resolve()
        log=io.StringIO(); suite=unittest.defaultTestLoader.loadTestsFromName('test_frozen_m4_control_metadata')
        checked=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        (REVIEW/'source-tests.log').write_text(log.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=checked.testsRun,failures=len(checked.failures),errors=len(checked.errors),skipped=len(checked.skipped))
        assert checked.testsRun == 12 and checked.wasSuccessful() and not checked.skipped
        audit_path=D/'Reviews/shared-m4-controls292-audit-01/verification.json'; audit=read(audit_path)
        audit_owner=read(C/'shared-m4-controls292-audit-owner-01/result.json'); audit_job=audit_owner['owned_job']
        assert audit_owner['complete'] and audit_owner['finished'] and audit_job['returncode']==0 and audit_job['all_processes_closed']
        assert audit_owner['verification']==dict(path=str(audit_path),**record(audit_path))
        assert audit['complete'] and audit['finished'] and audit['source_records']==3505 and audit['missing_count']==0 and audit['mismatch_count']==16
        protocol_path=SDK/(BASE+'protocols/P5-local-m4-observer-control-v3.json')
        plan_path=SDK/(BASE+'P5/native-group-ten-control-v1/plan.json')
        parent,plan=read(protocol_path),read(plan_path)
        assert audit['protocol']==dict(path=str(protocol_path),**record(protocol_path))
        fresh=[]; total=0
        for row in parent['source_records']:
            path=(SDK/row['workspace_path']).resolve(strict=True); assert path.is_relative_to(SDK.resolve())
            total+=path.stat().st_size; assert total<=1024**3 and path.stat().st_size<=256*1024**2
            raw=path.read_bytes().replace(b'\r\n',b'\n')
            fresh.append(dict(workspace_path=row['workspace_path'],canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
        assert len(fresh)==3505
        model=load('frozen293_original_artifacts',D/'Reviews/shared-m4-gate291-source-01/source'/SCRIPTS/'shared_m4_runtime_contract.py')
        artifacts=model.artifacts(SDK,data=D,runtime=D/'Runtime'/model.PROJECTION_NAME,
            cache=Path(r'C:\Projects\nmsdk-axone-builds')/model.BUILD_NAME/'CMakeCache.txt',
            tools_root=D/'Reviews/shared-m4-gate291-source-01/source')
        seal=load('frozen293_original_sealer',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        baseline=D/plan['baseline_pointer_relative']; assert read(baseline)['manifest']['sha256']==h.BASELINE
        with redirect_stdout(io.StringIO()):
            seal.verify(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=baseline,
                maximum_bytes=16*1024**3,maximum_files=100000))
        assert shutil.disk_usage(D).free >= 64*1024**3 + 35*1024**3 + 256*1024**2 + 16*1024**3
        registry=Path(h.REGISTRY); assert not registry.exists()
        pool=DiskCapacity.create(registry,D,'7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',64*1024**3)
        with pool.transaction() as db: quantities=pool.quantities(db)
        assert quantities==dict(reserved_bytes=0,committed_bytes=0,capacity_bytes=64*1024**3)
        recipe,prepared=h.prepare(parent,plan,fresh,record(registry/'capability.json'),declaration['root_commit'],record(audit_path))
        assert set(recipe['external_metadata_binding']['refreshed_source_paths'])=={r['workspace_path'] for r in audit['mismatch_examples']}
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        assert all(record(source/r['workspace_path'])=={k:r[k] for k in ('bytes','sha256')} for r in rows)
        save(REVIEW/'protocol.json',recipe); save(REVIEW/'plan.json',prepared)
        save(REVIEW/'capacity.json',dict(capability=read(registry/'capability.json'),capability_record=record(registry/'capability.json'),quantities=quantities))
        state.update(complete=True,producer_root=declaration['root_commit'],source_records=rows,
            inspected_source_files=len(fresh),refreshed_source_files=16,runtime_files=len(artifacts['runtime_files']),
            all_five_sdks_unchanged=True,compiled_root=h.ROOT,protocol=record(REVIEW/'protocol.json'),plan=record(REVIEW/'plan.json'),
            capacity=record(REVIEW/'capacity.json'),new_pool_quantities=quantities,old_audit=dict(path=str(audit_path),**record(audit_path)),
            physical_case_count=11,parallel_workers=10,windows=99,samples_per_window=30001)
    except Exception: state['error']=traceback.format_exc()
    state['finished']=True; save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']: return worker()
    assert not sys.argv[1:]; declaration=read(OWN/'source.json'); assert record(__file__)==declaration['entry_record']
    OWNER.mkdir(exist_ok=False); state=dict(kind='axone_frozen_m4_external_metadata_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/frozen-m4-control293-job-01',
            memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=1800) as owned: job=owned.wait()
        state['owned_job']=job; path=REVIEW/'verification.json'; proof=read(path); state['verification']=dict(path=str(path),**record(path))
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete']; state['complete']=True
    except Exception: state['error']=traceback.format_exc()
    state['finished']=True; save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__': raise SystemExit(main())
