"""Measure complete extended-path source/partial inventories; modify neither SDK."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-longpaths313-inventory-source-01';OWNER=C/'portable-longpaths313-inventory-owner-01';OUT=D/'Reviews/portable-longpaths313-inventory-01'
HELPER_ROOT='9eb032b6f31754f7ce9ec09ec03784db9466978e'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1'
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def small(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())

def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())

def save(path,value,maximum=1024**2):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=maximum
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']

def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)

def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_portable_longpaths313_inventory',finished=False,complete=False,models_executed=False,old_bundle_accepted=False,partial_clone_repaired=False)
    try:
        own=small(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        qualifier=small(C/'portable-longpaths313-owner-01/result.json')
        proof_path=D/'Reviews/portable-longpaths313-source-01/verification.json'
        assert qualifier['finished'] and qualifier['complete'] and natural(qualifier['owned_job'])
        assert record(proof_path)==dict(bytes=961,sha256='0f1f23973845c4033815467d57b86d7f2ee00ccf53b849fe4811c1a033436e4e')
        proof=small(proof_path);assert proof['complete'] and proof['producer_root']==HELPER_ROOT and proof['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        helper=D/'Reviews/portable-longpaths313-source-01/tools/portable_startup17.py'
        assert git(CACHE,'show',HELPER_ROOT+':Scripts/StructTrain/AxoneTimeLearner/portable_startup17.py')==helper.read_bytes()
        spec=importlib.util.spec_from_file_location('portable313_inventory_helper',helper);portable=importlib.util.module_from_spec(spec);spec.loader.exec_module(portable)
        original=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e');partial=D/'S03'
        closed=small(C/'portable-startup310-owner-03/result.json')
        assert closed['finished'] and not closed['complete'] and closed['owned_job']['all_processes_closed'] and not closed['owned_job']['descendants_terminated']
        before=source_closure(original);assert before['root']['head']==portable.ROOT
        source=portable.functional(portable.inventory(original))
        actual=portable.functional(portable.inventory(partial))
        missing=sorted(source.keys()-actual.keys());extra=sorted(actual.keys()-source.keys())
        changed=sorted(name for name in source.keys()&actual.keys() if source[name]!=actual[name])
        inventory=OUT/'source-functional-inventory.json'
        save(inventory,dict(kind='axone_extended_path_functional_inventory',compiled_root=portable.ROOT,files=source,
            total_bytes=sum(r['bytes'] for r in source.values())),64*1024**2)
        differences=OUT/'partial-differences.json'
        save(differences,dict(missing=missing,extra=extra,changed=changed),64*1024**2)
        assert source_closure(original)==before
        state.update(complete=True,producer_root=own['root_commit'],original_source_unchanged=True,
            original_functional_files=len(source),original_functional_bytes=sum(r['bytes'] for r in source.values()),
            partial_functional_files=len(actual),partial_functional_bytes=sum(r['bytes'] for r in actual.values()),
            missing_files=len(missing),extra_files=len(extra),changed_files=len(changed),
            maximum_archive_member_length=max(len('sdk/'+name) for name in source),
            source_inventory=dict(path=str(inventory),**record(inventory)),partial_differences=dict(path=str(differences),**record(differences)),
            snapshot_is_not_portable_bundle_admission=True,old_ordinary_path_inventory_not_promoted=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1

def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=small(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_longpaths313_inventory_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-longpaths313-inventory-job-01',memory_bytes=3*1024**3,maximum_processes=8,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and small(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
