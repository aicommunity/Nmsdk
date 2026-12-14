"""Qualify bounded materialization using isolated Git fixtures only."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import subprocess
import sys
import traceback
import tempfile
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-materializer447-source-02'
OWNER = C/'p7-materializer447-owner-02'
OUT = D/'Reviews/p7-materializer447-02'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

MIB,GIB = 1024**2,1024**3
PREFIX = 'Scripts/StructTrain/AxoneTimeLearner/'


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=MIB):
    assert record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'],maximum)


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    packet = own['packet_verification'];assert record(OWN/packet['name']) == {k:packet[k] for k in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_bounded_P7_materialization_targeted_qualification' and p['schema_version'] == 1
    assert p['models_allowed'] is p['compiler_allowed'] is p['sdk_creation_allowed'] is False
    assert p['limits'] == dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)
    return own,p


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,sdk_created=False,
               scientific_P7_admitted=False,old_suites_repeated=False,
               actual_full_P7_source_materialized=False,metadata_fixture_is_scientific_configuration=False)
    try:
        own,p=declaration();assert p['expected_tests'] == 2
        before=source_closure(SDK);original=p['original447']
        previous_owner=bound(original['owner']);previous=bound(original['proof'])
        job=previous_owner['owned_job']
        assert previous_owner['finished'] and not previous_owner['complete'] and previous['finished'] and not previous['complete']
        assert job['execution'] == 'process_error' and job['returncode'] == 1 and job['validity'] == 'valid'
        assert job['all_processes_closed'] and not job['descendants_terminated']
        assert previous_owner['verification'] == original['proof']
        assert previous['source_tests'] == dict(tests_run=9,failures=0,errors=2,skipped=0)
        targeted=('test_corrupted_last_blob_is_detected_before_writing_it',
                  'test_missing_unrelated_blob_does_not_trigger_archive_traversal')
        for ref in (original['tests'],original['module'],original['log']):
            assert record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}
        assert (OWN/'p7_bounded_materialization.py').read_bytes() == Path(original['module']['path']).read_bytes()
        def methods(raw):
            tree=ast.parse(raw)
            cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name == 'BoundedP7MaterializationTests')
            return {n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
        old=methods(Path(original['tests']['path']).read_bytes())
        new=methods((OWN/'test_p7_bounded_materialization.py').read_bytes())
        retained=sorted(name for name in old if name.startswith('test_') and name not in targeted)
        assert len(retained) == 7 and set(new) == set(old)
        log=Path(original['log']['path']).read_text(encoding='utf-8').splitlines()
        for name in (*retained,'setUp','run_git','materialize'):
            assert ast.dump(old[name],include_attributes=False) == ast.dump(new[name],include_attributes=False)
        for name in retained:
            assert len([line for line in log if line.startswith(name+' (') and line.endswith(' ... ok')]) == 1
            assert not any(isinstance(n,ast.Attribute) and n.attr == 'own_blob' for n in ast.walk(new[name]))
        folder=OUT/'fixtures';folder.mkdir();tempfile.tempdir=str(folder)
        for name in ('p7_bounded_materialization','test_p7_bounded_materialization'):
            spec=importlib.util.spec_from_file_location(name,OWN/(name+'.py'))
            module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
        cls=sys.modules['test_p7_bounded_materialization'].BoundedP7MaterializationTests
        suite=unittest.TestSuite(cls(name) for name in targeted)
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        state['source_tests']=counts
        assert counts == dict(tests_run=2,failures=0,errors=0,skipped=0)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
                     original447_negative_preserved=True,retained_passing_test_ids=retained,
                     retained_passing_tests=7,actual_targeted_tests=2,composite_accepted_test_cases=9,
                     materializer_module_bytes_unchanged=True,passing_cases_and_shared_setup_AST_unchanged=True,
                     Windows_fixture_attributes_corrected_only_in_own_blob=True,
                     declared_metadata_only_boundary_files=35642)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'p7-materializer447-job-02',
                         **read(OWN/'protocol.json')['limits']) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
