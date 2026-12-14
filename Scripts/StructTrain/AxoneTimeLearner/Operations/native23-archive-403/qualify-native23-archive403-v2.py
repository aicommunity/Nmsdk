"""Qualify archive/SQLite reading against private fixtures and a retained pre-create failure."""
import ast
import re
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'native23-archive403-source-02'
OWNER = C/'native23-archive403-owner-02'
OUT = D/'Reviews/native23-archive403-02'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path)=={key:package[key] for key in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                                  stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']
        assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':
            ast.parse(path.read_bytes(),filename=str(path))
    assert Path(__file__).read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy=read(OWN/'protocol.json')
    assert policy['kind']=='axone_native23_archive_reading_qualification' and policy['schema_version']==2
    assert policy['expected_targeted_tests']==1 and policy['actual_native_reading_complete'] is False
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['limits']==dict(memory_bytes=512*1024**2,maximum_processes=16,maximum_wall_seconds=900)
    return own,policy


def retained_tests(policy,module):
    old=policy['retained_source_tests']
    for ref in (old['owner'],old['proof'],old['log']):
        assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    owner=read(old['owner']['path']);proof=read(old['proof']['path'])
    job=owner['owned_job']
    assert owner['finished'] and not owner['complete'] and owner['verification']==old['proof']
    assert job['execution']=='process_error' and job['returncode']==1 and job['validity']=='valid'
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert proof['source_tests']==dict(tests_run=16,failures=0,errors=1,skipped=0)
    text=Path(old['log']['path']).read_text(encoding='utf-8')
    matched=re.findall(r'^(test_\w+) \(native23_archive_reading_tests403.Native23ArchiveReadingTests\.\1\) \.\.\. (ok|ERROR)$',text,re.M)
    failed='test_reserved_or_wrong_actual_or_wrong_closure_is_not_settled'
    assert len(matched)==16 and len({name for name,status in matched})==16
    assert [name for name,status in matched if status=='ERROR']==[failed]
    assert sum(status=='ok' for name,status in matched)==15
    assert 'PermissionError: [WinError 32]' in text and 'capacity.sqlite3' in text and 'tempfile.py' in text
    original=git(GIT,CACHE,'show','303b9117512e8e2aa99779c393b0faaf4ddcf986:Scripts/StructTrain/AxoneTimeLearner/test_native23_archive_reading.py')
    old_tree=ast.parse(original);new_tree=ast.parse((OWN/'test_native23_archive_reading.py').read_bytes())
    original_class=next(n for n in old_tree.body if isinstance(n,ast.ClassDef) and n.name=='Native23ArchiveReadingTests')
    changed_class=next(n for n in new_tree.body if isinstance(n,ast.ClassDef) and n.name==original_class.name)
    imports=[n for n in new_tree.body if isinstance(n,ast.ImportFrom) and n.module=='contextlib']
    assert len(imports)==1 and ast.dump(imports[0])==ast.dump(ast.parse('from contextlib import closing').body[0])
    new_tree.body.remove(imports[0])
    calls={n.name for n in original_class.body if isinstance(n,ast.FunctionDef) and
        any(isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute) and
            isinstance(c.func.value,ast.Name) and c.func.value.id=='self' and c.func.attr=='mutate_row' for c in ast.walk(n))}
    assert calls=={failed}
    old_method=next(n for n in original_class.body if isinstance(n,ast.FunctionDef) and n.name=='mutate_row')
    new_index=next(i for i,n in enumerate(changed_class.body) if isinstance(n,ast.FunctionDef) and n.name=='mutate_row')
    assert ast.dump(old_method.args)==ast.dump(changed_class.body[new_index].args)
    expected=ast.parse("with closing(sqlite3.connect(self.base/'registry/capacity.sqlite3')) as db:\n    with db:db.execute(sql,arguments)").body
    assert [ast.dump(n) for n in changed_class.body[new_index].body]==[ast.dump(n) for n in expected]
    changed_class.body[new_index]=old_method
    assert ast.dump(old_tree)==ast.dump(new_tree)
    assert (OWN/'native23_archive_reading.py').read_bytes()==git(GIT,CACHE,'show',
        '303b9117512e8e2aa99779c393b0faaf4ddcf986:Scripts/StructTrain/AxoneTimeLearner/native23_archive_reading.py')
    return failed,proof['source_tests']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,
               actual_native_reading_complete=False,full_P8_accepted=False)
    try:
        own,policy=declaration()
        before=source_closure(SDK)
        for old in policy['qualified_components']:
            for ref in (old['owner'],old['proof']):
                assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
            owner=read(old['owner']['path']);proof=read(old['proof']['path'])
            assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
            assert owner['verification']==old['proof'] and proof['complete']
            assert proof['source_tests']==dict(tests_run=old['tests_run'],failures=0,errors=0,skipped=0)
        entry=load('native23_read403_entry',OWN/'read-native23-403.py')
        module=entry.dependencies(OWN)
        native_policy=read(OWN/'native396-protocol.json')
        assert record(OWN/'native396-protocol.json')==policy['native396_policy_record']
        assert (OWN/'native396-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',
            own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-first-actual-joint-native23-backend395-v1.json')
        module.declaration(native_policy)
        accepted=read(policy['qualified_components'][0]['proof']['path'])
        for name in ('joint_calibration_observation','joint_calibration_series','native_threshold_proposal_reading',
                     'native23_calibration_reading','readiness21_closed_reading','scoped_native_process_reading',
                     'own_feedback_trace_reading','native23_own_feedback_case_reading','native23_closed_composition'):
            assert (OWN/(name+'.py')).read_bytes()==git(GIT,CACHE,'show',accepted['producer_root']+
                ':Scripts/StructTrain/AxoneTimeLearner/'+name+'.py')
        tests=load('native23_archive_reading_tests403',OWN/'test_native23_archive_reading.py')
        failed,original_counts=retained_tests(policy,module)
        suite=unittest.TestSuite([tests.Native23ArchiveReadingTests(failed)])
        with (OUT/'tests.stderr.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        state.update(original_source_tests=original_counts,targeted_source_tests=counts,
            retained_passed_test_cases=15,only_failed_fixture_test_repeated=True,production_module_unchanged=True)
        assert counts==dict(tests_run=1,failures=0,errors=0,skipped=0)
        state['qualified_test_cases']=16
        artifacts=module.artifact_binding(native_policy)
        assert artifacts['complete'] and artifacts['compiler_executed'] is False
        negative=module.bound(native_policy['negative391_proof'],1024**2)
        assert negative['complete'] and negative['native_child_not_created'] and negative['quantity_settled']
        terminal=module.bound(negative['original_terminal'],1024**2)
        assert terminal['finished'] and terminal['models_executed'] is None and not terminal['native_checks_passed']
        old_policy=module.read(D/'NativeChecks'/native_policy['failed_attempt_id']/'source-protocol.json',1024**2)
        assert old_policy['attempt_id']==native_policy['failed_attempt_id']
        sealer=load('native23_archive403_root_only',OWN/'archive_sealer.py')
        sealer.root_identity(D,old_policy['archive_id'])
        first=module.snapshot(D,old_policy,negative['closed_archive'])
        assert first['pointer']['status']['process_closure']=='not_started'
        quantity=module.allocation(D,old_policy,first['pointer'],terminal['capacity_ticket'])
        second=module.snapshot(D,old_policy,negative['closed_archive'])
        assert first==second and quantity['complete'] and quantity['registry_read_only']
        assert module.record(negative['original_terminal']['path'])=={k:negative['original_terminal'][k] for k in ('bytes','sha256')}
        assert module.record(negative['permanent_claim']['path'])=={k:negative['permanent_claim'][k] for k in ('bytes','sha256')}
        state.update(actual_negative391_archive_and_quantity_read=True,actual_artifact_chain_read=True,
            actual_negative391_files=len(first['files']),actual_negative391_bytes=first['total_bytes'],
            original_negative_models_executed_preserved=None,capacity_registry_changed_by_reader=False,
            qualified_reader_entry_record=record(OWN/'read-native23-403.py'),
            qualified_archive_module_record=record(OWN/'native23_archive_reading.py'),
            actual_native23_read=False)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],base_sdk_unchanged=True,
                     actual_cases_from_native23_read=False,source_fixtures_are_model_results=False)
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:
        return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json')
    assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,actual_native_reading_complete=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'native23-archive403-job-02',memory_bytes=512*1024**2,
                         maximum_processes=16,maximum_wall_seconds=900) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True
    save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':
    raise SystemExit(main())
