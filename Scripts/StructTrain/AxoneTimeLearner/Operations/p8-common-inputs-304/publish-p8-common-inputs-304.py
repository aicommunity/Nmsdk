"""Verify exact Git publication of 400 source-only panels; do not repeat tests or models."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'p8-common-input304-publication-source-01';REVIEW=D/'Reviews/p8-common-input304-publication-01';OWNER=C/'p8-common-input304-publication-owner-01'
QUALIFIED=D/'Reviews/p8-common-input304-source-01'
PREFIX='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/common-input-panels-v1/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path.insert(0,str(SDK))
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


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_p8_common_input304_publication',finished=False,complete=False,models_executed=False,
        experiments_performed=False,source_tests_repeated=False,runtime_enabled=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for package in own['packs']:
            path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        proof_path=QUALIFIED/'verification.json';proof=read(proof_path);owner=read(C/'p8-common-input304-source-owner-01/result.json')
        assert proof['finished'] and proof['complete'] and proof['producer_root']=='1984573c8f8e7b2ffb9c4635a46f622f2c2c0b75'
        assert proof['tests']==dict(tests_run=20,failures=0,errors=0,skipped=0)
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and owner['verification']==dict(path=str(proof_path),**record(proof_path))
        index_path=Path(proof['index']['path']);assert record(index_path)=={k:proof['index'][k] for k in ('bytes','sha256')}
        raw=git(CACHE/'Bin','show',own['bin_commit']+':'+PREFIX+'index.json');assert raw==index_path.read_bytes()
        index=json.loads(raw);assert index['panel_count']==400 and index['distinct_input_rosters']==360 and index['runtime_execution_allowed'] is False
        files=total=0
        for row in index['panels']:
            assert row['workspace_path'].startswith(PREFIX)
            expected={k:row[k] for k in ('bytes','sha256')};original=QUALIFIED/'generated'/row['workspace_path']
            assert record(original)==expected
            data=git(CACHE/'Bin','show',own['bin_commit']+':'+row['workspace_path'])
            assert dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())==expected and json.loads(data)['runtime_execution_allowed'] is False
            files+=1;total+=len(data)
        assert files==400 and total==proof['panel_bytes']
        for row in proof['corpus_records']:
            raw=git(CACHE/'Bin','show',proof['corpus_bin_commit']+':'+row['workspace_path'])
            assert dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())=={k:row[k] for k in ('bytes','sha256')}
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        publication=dict(bin_commit=own['bin_commit'],index_workspace_path=PREFIX+'index.json',index_record=record(index_path),panel_count=files,runtime_execution_allowed=False)
        save(C/'p8-common-input304-source-01/publication.json',publication)
        state.update(complete=True,producer_root=own['root_commit'],publication=publication,panel_bytes=total,
            all_401_git_files_exactly_verified=True,all_five_sdks_unchanged=True,corpus_inputs_unchanged=True,
            source_qualification=dict(path=str(proof_path),**record(proof_path)))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_p8_common_input304_publication_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/p8-common-input304-publication-job-01',
            memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:job=owned.wait()
        proof=read(REVIEW/'verification.json');state.update(owned_job=job,verification=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json')))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
