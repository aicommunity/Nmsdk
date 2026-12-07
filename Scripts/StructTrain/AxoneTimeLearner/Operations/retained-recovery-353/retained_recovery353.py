"""Shared metadata admission for two independent read-only retained-data jobs."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OLD=C/'audit-retained-postcal352.py'
OLD_RECORD=dict(bytes=17864,sha256='42c5f4f1ba66cb7125cc484956ad7a66e3bb8948bc34922027f59fe7b45cf3dd')


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def base():
    assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
    assert record(OLD)==OLD_RECORD
    spec=importlib.util.spec_from_file_location('retained353_original352',OLD)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def publication(b,own,entry):
    own=Path(own);value=read(own/'source.json');assert record(entry)==value['entry_record']
    for row in value['packs']:
        path=own/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(b.GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',
                str(b.CACHE/row['repository_path']),'index-pack','--stdin'],stdin=stream,
                capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert b.git(b.CACHE,'show',value['root_commit']+':'+value['workspace_path'])==Path(entry).read_bytes()
    assert b.git(b.CACHE,'rev-parse',value['root_commit']+':Bin').decode().strip()==value['bin_commit']
    for row in value['files']:
        path=own/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert b.git(b.CACHE,'show',value['root_commit']+':'+row['workspace_path'])==path.read_bytes()
    policy=read(own/'protocol.json')
    assert json.loads(b.git(b.CACHE/'Bin','show',value['bin_commit']+':'+value['protocol_path']))==policy
    assert policy['runtime_execution_allowed'] is False and policy['p7_parent_admitted'] is False
    old,recipe=b.publication()
    assert old['root_commit']=='fd904b1e2558ddc6e6a08ceb23534eb530333afb'
    assert record(b.OWN/'protocol.json')==policy['original_audit_recipe_record']
    assert [r['ordinal'] for r in recipe['cases']]==list(range(60,70))
    return value,policy


def closed_inputs(b,policy):
    documents={}
    for key,row in policy['closed_inputs'].items():
        assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        documents[key]=read(row['path'])
    owner=documents['package_owner'];job=documents['package_job'];proof=documents['package_proof']
    assert owner['finished'] is True and owner['complete'] is False and owner['owned_job']==job
    assert job['all_processes_closed'] is True and job['descendants_terminated'] is False
    assert job['validity']=='valid' and job['execution']=='process_error' and job['returncode']==1
    assert job['job_name']==r'Local\AxoneWorker-52ce295e-5e62-4772-9a7c-6e422e9e176e'
    assert job['process_times']['creation_filetime']=='134411539477325203'
    assert job['process_times']['exit_filetime']=='134411574568139362'
    assert proof['finished'] is True and proof['complete'] is False
    assert proof['models_executed'] is proof['native21_started'] is False
    assert 'retained_namespace_changed' in proof['error']
    audit=documents['postcal_owner']
    assert audit['finished'] is True and audit['complete'] is False and 'audit_job' not in audit
    assert audit['phase']=='waiting_for_package350_closure' and 'package350_not_positive_closed' in audit['error']
    assert not (D/'Reviews/retained-postcal352-audit-job-01').exists()
    assert b.natural(audit['qualification_job'])
    qualification_path=Path(audit['qualification']['path'])
    assert record(qualification_path)=={k:audit['qualification'][k] for k in ('bytes','sha256')}
    qualification=read(qualification_path)
    assert qualification['complete'] is True and qualification['producer_root']=='fd904b1e2558ddc6e6a08ceb23534eb530333afb'
    assert qualification['tests']==dict(tests_run=17,failures=0,errors=0,skipped=0)
    return documents


def run_owned(b,entry,owner,out,job_path,*,memory,wall,maximum_bytes,
              kind='axone_retained353_readonly_owner',producer_root=None,save_func=None):
    owner.mkdir(exist_ok=False);out.mkdir(exist_ok=False)
    writer=save_func or b.save
    state=dict(kind=kind,complete=False,finished=False,
               models_executed=False,numeric_trace_audit_repeated=False,p7_parent_admitted=False,
               pid=os.getpid(),entry=str(entry))
    if producer_root is not None:state['producer_root']=producer_root
    writer(owner/'result.json',state)
    try:
        with b.OwnedWorker(python=sys.executable,entry=entry,arguments=['--worker'],output=job_path,
                memory_bytes=memory,maximum_processes=16,maximum_wall_seconds=wall) as child:
            stop=None
            while True:
                total=sum(p.stat().st_size for root in (out,job_path) for p in root.rglob('*') if p.is_file())
                if total>=maximum_bytes-1024**2 or b.shutil.disk_usage(D).free<64*1024**3:
                    stop='metadata_output_or_disk_budget'
                job=child.cancel() if stop else child.poll()
                if job is not None:break
                b.time.sleep(2)
        state.update(owned_job=job,stop_reason=stop)
        proof=out/'verification.json'
        if proof.exists():
            state['verification']=dict(path=str(proof),**record(proof))
            state['complete']=b.natural(job) and read(proof)['complete'] is True and stop is None
        else:state['verification_missing']=True
    except Exception:state['error']=b.traceback.format_exc()
    state['finished']=True;writer(owner/'result.json',state)
    return 0 if state['complete'] else 1
