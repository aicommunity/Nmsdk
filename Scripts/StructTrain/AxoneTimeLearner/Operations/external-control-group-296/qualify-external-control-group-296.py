"""Bounded real-kernel qualification of new external control ticket preparation."""
import ast
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'external-control296-source-01'
OWNER=C/'external-control296-owner-01'
REVIEW=D/'Reviews/external-control296-source-01'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-C',str(repo),*args],creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_external_control_group_source_qualification',finished=False,complete=False,models_executed=False,
        compiler_repeated=False,previous_12_or_43_tests_repeated=False,physical_1plus10_qualified=False,
        runtime_dispatch_qualified=False,production_slot_implemented=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for package in own['packs']:
            path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:
                result=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert result.returncode==0
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        assert git(CACHE,'ls-tree','-r','-z',own['root_commit'],'--','Tests/Integration')==git(CACHE,'ls-tree','-r','-z','4429c5d86a709e7a4d0b319f7756944dc9347958','--','Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            assert git(CACHE,'rev-parse',own['root_commit']+':'+name)==git(CACHE,'rev-parse',before['2d04abb4']['root']['head']+':'+name)
        source=REVIEW/'source';rows=[]
        for name in own['files']:
            raw=git(CACHE,'show',own['root_commit']+':'+name);ast.parse(raw,filename=name)
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            rows.append(dict(workspace_path=name,**record(target)))
        assert (source/own['workspace_path']).read_bytes()==Path(__file__).read_bytes()
        scripts=source/SCRIPTS;sys.path.insert(0,str(scripts))
        g=importlib.import_module('frozen_m4_control_group')
        assert Path(g.__file__).resolve()==(scripts/'frozen_m4_control_group.py').resolve()
        actual=g.external_protocol_valid(g.PROTOCOL,g.h.TEST)
        state['actual_external_protocol']=dict(path=str(g.PROTOCOL),**record(g.PROTOCOL))
        assert len(actual['source_records'])==3505
        fixtures=REVIEW/'job-fixtures';fixtures.mkdir();os.environ['AXONE_EXTERNAL_CONTROL_FIXTURES']=str(fixtures)
        log=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('test_frozen_m4_control_group')
        checked=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        (REVIEW/'source-tests.log').write_text(log.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=checked.testsRun,failures=len(checked.failures),errors=len(checked.errors),skipped=len(checked.skipped))
        assert checked.testsRun==15 and checked.wasSuccessful() and not checked.skipped
        groups=[];slots=0
        for registry in sorted(fixtures.glob('*/registry')):
            dirs=list((registry/'groups').iterdir());assert len(dirs)==1
            manifest=read(dirs[0]/'manifest.json');closed=read(dirs[0]/'state.json')
            assert closed['state']=='closed' and all(v['pids']==[] for v in closed['closure']['jobs'])
            slots+=len(manifest['workers'])
            groups.append(dict(directory=str(registry),workers=len(manifest['workers']),all_kernel_jobs_closed=True))
        assert len(groups)==3 and slots==12
        backends={}
        for name in ('native_group_admission.py','windows_group_reservation.py','windows_group_coordinator.py','windows_owned_worker.py'):
            path=SDK/SCRIPTS/name;backends[name]=record(path)
            assert (source/SCRIPTS/name).exists() is False
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        assert all(record(source/r['workspace_path'])=={k:r[k] for k in ('bytes','sha256')} for r in rows)
        state.update(complete=True,producer_root=own['root_commit'],source_records=rows,ast_files=len(rows),
            original_backends=backends,all_five_sdks_unchanged=True,actual_private_fixture_jobs=slots,
            private_fixture_groups=groups,source_only_group_preparation_accepted=True,
            runtime_qualification_native_still_required=True,old_native_or_queue_changed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_external_control_group_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/external-control296-job-01',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=1800) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(REVIEW/'verification.json');state['verification']=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
