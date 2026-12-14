"""Bind the accepted outer pipeline to exact Git launch bytes without executing it."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'frozen-control301-publication-source-01'
OWNER=C/'frozen-control301-publication-owner-01'
OUT=D/'Reviews/frozen-control301-publication-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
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


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_frozen_control_pipeline_publication',finished=False,complete=False,models_executed=False,
        source_tests_repeated=False,native_execution_invoked=False,metadata_handoff_performed=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for package in own['packs']:
            path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:
                result=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert result.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',own['root_commit']+':'+own['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        qualified=D/'Reviews/frozen-control301-source-01';candidate_path=OWN/'publication-candidate.json'
        assert record(candidate_path)==own['candidate_record'];candidate=read(candidate_path)
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',candidate['bin_commit']+':'+candidate['workspace_path']],creationflags=0x08000000)
        assert raw==(qualified/'launch.json').read_bytes() and dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==candidate['record']
        sys.path.insert(0,str(qualified/'source/Scripts/StructTrain/AxoneTimeLearner'))
        import frozen_m4_control_pipeline as pipeline
        manifest=read(C/'frozen-control301-source-01/source.json')
        proof=read(qualified/'verification.json');owner=read(C/'frozen-control301-source-owner-01/result.json')
        assert manifest['root_commit']=='a155e212f21d8d2f7847331b9efd0e6bab2da0f2'
        assert proof['finished'] and proof['complete'] and proof['pipeline_source_accepted'] and proof['producer_root']==manifest['root_commit']
        assert proof['retained_outer_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0)
        assert owner['finished'] and owner['complete'] and pipeline.natural(owner['owned_job'])
        assert owner['verification']==dict(path=str(qualified/'verification.json'),**record(qualified/'verification.json'))
        actual=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',manifest['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/frozen_m4_control_pipeline.py'],creationflags=0x08000000)
        assert actual==Path(pipeline.__file__).read_bytes()
        assert json.loads(raw)==pipeline.configuration(manifest['root_commit'])
        preflight,_,_,_=pipeline.preflight();state['actual_preflight']=preflight
        sequence=read(C/'native-sequence288-owner-01/result.json');ready=read(C/'native-sequence288-owner-01/ready.json')
        parents=[read(C/name)for name in ('private-peer175266-native-owner-01/result.json','interleaved195270-native-owner-02/result.json')]
        try:pipeline.boundary(sequence,ready,parents,'35ee1a4c2909782d3baa9004df34222483933b04');state['actual_current_boundary_admitted']=True
        except ValueError as error:state['actual_current_boundary_refusal']=str(error)
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        save(C/'frozen-control301-source-01/publication.json',candidate)
        state.update(complete=True,producer_root=own['root_commit'],publication=dict(path=str(C/'frozen-control301-source-01/publication.json'),**record(C/'frozen-control301-source-01/publication.json')),
            bin_commit=candidate['bin_commit'],launch=record(qualified/'launch.json'),exact_git_launch_bytes_verified=True,
            all_five_sdks_unchanged=True,source_configuration_accepted=True,physical_1plus10_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_frozen_control_pipeline_publication_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/frozen-control301-publication-job-01',
            memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=900) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(OUT/'verification.json');state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
