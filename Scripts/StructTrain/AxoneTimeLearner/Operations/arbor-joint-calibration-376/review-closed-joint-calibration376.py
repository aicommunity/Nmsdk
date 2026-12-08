"""Read closed source artifacts, preserving the original negative lifecycle.

No tests, generation, compiler, model, Train, Cal or Test are repeated.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=C.parent/'nmsdk-axone-timelearner'
OLD=C/'joint-calibration376-source-01';RETAINED=D/'Reviews/joint-calibration376-01'
OWN=C/'joint-calibration376-closed-review-source-03';OUT=D/'Reviews/joint-calibration376-closed-review-03'
OWNER=C/'joint-calibration376-closed-review-owner-03'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def rec(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


class Blobs:
    """One read-only Git process per repository, bounded one blob at a time."""
    def __init__(self,repo):
        self.repo=Path(repo);self.p=None;self.reads=0;self.errors=None
    def __enter__(self):
        # -C lets Git resolve submodule gitdir pointer files at THEIR own path.
        # The explicit work tree still prevents common core.worktree aliases.
        self.error_path=OUT/('git-'+self.repo.name+'-stderr.log');self.errors=self.error_path.open('xb')
        self.p=subprocess.Popen([str(GIT),'-C',str(self.repo),'--work-tree='+str(self.repo),
            'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.errors,creationflags=0x08000000)
        return self
    def get(self,commit,path):
        assert len(commit)==40 and '\n' not in path and '\r' not in path and not path.startswith('/') and '..' not in path
        self.p.stdin.write((commit+':'+path+'\n').encode());self.p.stdin.flush()
        header=self.p.stdout.readline(1024).split();assert len(header)==3 and header[1]==b'blob',header
        size=int(header[2]);assert 0<=size<=1024**2
        value=self.p.stdout.read(size);assert len(value)==size and self.p.stdout.read(1)==b'\n'
        self.reads+=1;return value
    def __exit__(self,kind,error,tb):
        try:
            try:self.p.stdin.close()
            finally:self.p.stdout.close()
            code=self.p.wait(timeout=30)
            self.errors.flush();assert self.error_path.stat().st_size<=65536
            if kind is None:assert code==0,self.error_path.read_text(errors='replace')
        except Exception:
            if kind is None:raise
            # Keep the original operation error; exact OS stderr remains saved.
        finally:self.errors.close()


def progress(phase,**values):
    raw=(json.dumps(dict(phase=phase,**values),sort_keys=True)+'\n').encode();assert len(raw)<16384
    temp=OUT/'progress.tmp';temp.write_bytes(raw);os.replace(temp,OUT/'progress.json')


def namespace(phase):
    # Current reader boundaries, NOT a reconstruction of a missing old snapshot.
    digest=hashlib.sha256();count=0;total=0;last=0.
    for folder,dirs,files in os.walk(SDK):
        dirs[:]=sorted(d for d in dirs if d!='.git')
        assert '__pycache__' not in dirs,'frozen_sdk_bytecode_namespace'
        for name in sorted(files):
            if name=='.git':continue
            path=Path(folder)/name;assert path.suffix!='.pyc'
            size=path.stat().st_size;assert count<100000 and total+size<=8*1024**3
            relative=path.relative_to(SDK).as_posix()
            if time.monotonic()-last>=1.:
                progress(phase,files=count,bytes=total,current_file=relative,current_file_bytes=size);last=time.monotonic()
            row=rec(path)
            digest.update((relative+'\0'+str(row['bytes'])+'\0'+row['sha256']+'\n').encode())
            count+=1;total+=row['bytes'];assert count<=100000 and total<=8*1024**3
    return dict(files=count,bytes=total,sha256=digest.hexdigest())


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_joint_calibration_closed_source_artifact_review',complete=False,
        original_whole_qualification_accepted=False,original_forced_helper_preserved=True,
        tests_repeated=False,generation_repeated=False,compiler_executed=False,models_executed=False,
        native_fixture_bodies_executed=False,scientific_Cal_Test_performed=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert rec(__file__)==own['entry_record']
        for package in own['packs']:
            path=OWN/package['name'];assert rec(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:
                result=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert result.returncode==0
        with Blobs(CACHE) as root,Blobs(CACHE/'Bin') as bin,Blobs(CACHE/'Libraries/Nmsdk-PulseLib') as pulse:
            for row in own['files']:
                path=OWN/row['name'];assert rec(path)=={k:row[k] for k in ('bytes','sha256')}
                assert path.read_bytes()==root.get(own['root_commit'],row['workspace_path'])
                if path.suffix=='.py':ast.parse(path.read_bytes())
            assert (OWN/'protocol.json').read_bytes()==bin.get(own['bin_commit'],own['policy_workspace_path'])
            policy=read(OWN/'protocol.json');assert policy['kind']=='axone_joint_calibration_closed_source_review_protocol'
            for name,reference in policy['closed_records'].items():assert rec(reference['path'])=={k:reference[k] for k in ('bytes','sha256')}
            original=read(OLD/'source.json');proof=read(RETAINED/'verification.json')
            original_owner=read(C/'joint-calibration376-owner-01/result.json');job=original_owner['owned_job']
            assert original_owner['finished'] is True and original_owner['complete'] is False
            assert proof['finished'] is True and proof['complete'] is False
            assert proof['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
            assert proof['generated_conditions']==400 and proof['declared_cpp_fixtures']==20
            assert all(proof[k] is False for k in ('models_executed','native_fixture_bodies_executed','full_runtime_linked','independent_Cal_Test_performed','training_repeated','full_P8_accepted'))
            assert job['kind']=='axone_windows_owned_worker_result' and job['validity']=='valid' and job['execution']=='descendants_remaining'
            assert type(job['returncode']) is int and job['returncode']==1 and job['all_processes_closed'] is True and job['descendants_terminated'] is True
            assert job['job_pids_after_main_signal']==job['descendants_at_main_exit']==[5996]
            assert job['process_times']['creation_filetime']=='134412009517718320'
            life=read(RETAINED/'compiler-auxiliary-lifecycle.json');timeout=read(RETAINED/'compiler-auxiliary-timeout.json')
            assert life['operation_completed'] is True and 'operation_error' not in life
            assert life['observation_error']==dict(type='RuntimeError',message='compiler_nonconsole_auxiliary_natural_exit_wait_expired')
            assert timeout['identities_captured_from_retained_process_handles'] is True and timeout['identity_query_errors']==[]
            rows=timeout['observed_nonconsole_auxiliary_identities'];assert rows==timeout['last_nonconsole_auxiliaries'] and len(rows)==1
            helper=rows[0];assert helper['pid']==5996 and helper['creation_filetime']=='134412014653713184'
            expected=Path(policy['compiler']).parent/'vctip.exe';assert os.path.samefile(helper['executable'],expected)
            assert original['root_commit']==proof['producer_root']==policy['original_root']
            assert original['bin_commit']==proof['bin_source']==policy['original_bin']
            assert original['pulse_commit']==proof['pulse_source']==policy['original_pulse']
            for row in original['files']:
                assert rec(OLD/row['name'])=={k:row[k] for k in ('bytes','sha256')}
                assert (OLD/row['name']).read_bytes()==root.get(original['root_commit'],row['workspace_path'])
            progress('current_sdk_git_closure_before')
            before=source_closure(SDK);assert before['root']['head']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
            ns=namespace('sdk_namespace_before');source=RETAINED/'source';records=read(RETAINED/'source-records.json')['records']
            for ordinal,(name,reference) in enumerate(records.items()):
                if ordinal%25==0:progress('retained_source_git_blobs',done=ordinal,total=len(records),current_file=name)
                path=source/name;assert rec(path)==reference
                if name.startswith('Bin/'):raw=bin.get(original['bin_commit'],name[4:])
                elif name.startswith('Libraries/Nmsdk-PulseLib/'):raw=pulse.get(original['pulse_commit'],name[len('Libraries/Nmsdk-PulseLib/'):])
                else:raw=root.get(original['root_commit'],name)
                assert path.read_bytes()==raw
            expected_units={'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborThresholdCalibration.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'}
            assert {r['workspace_path'] for r in proof['syntax']}==expected_units and len(proof['syntax'])==2
            for unit in proof['syntax']:
                assert type(unit['returncode']) is int and unit['returncode']==0 and rec(source/unit['workspace_path'])==unit['source']
                folder=RETAINED/Path(unit['workspace_path']).stem
                for name,key in (('syntax.rsp','response'),('stdout.log','stdout'),('stderr.log','stderr')):assert rec(folder/name)==unit[key]
                assert rec(unit['compiler']['path'])=={k:unit['compiler'][k] for k in ('bytes','sha256')}
                assert os.path.samefile(unit['compiler']['path'],policy['compiler'])
            base='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/joint-calibration-source-v1/'
            index_path=RETAINED/'generated'/base/'index.json';assert rec(index_path)==proof['generated_index']
            index=read(index_path);assert index['producer_root']==policy['original_root'] and index['condition_count']==400
            assert index['runtime_execution_allowed'] is False and index['models_executed'] is False and index['full_P8_accepted'] is False
            assert len(index['files'])==400 and len({r['workspace_path'] for r in index['files']})==400
            for row in index['files']:
                name=row['workspace_path'];assert name.startswith(base) and '..' not in name and '\\' not in name
                path=RETAINED/'generated'/name;assert rec(path)=={k:row[k] for k in ('bytes','sha256')}
            assert namespace('sdk_namespace_after')==ns
            progress('current_sdk_git_closure_after')
            assert source_closure(SDK)==before
            state.update(complete=True,review_producer_root=own['root_commit'],source_producer_root=original['root_commit'],
                original_source_checks=proof['source_tests'],actual_existing_syntax_units=2,configurations=400,
                reviewed_git_blobs=root.reads+bin.reads+pulse.reads,private_source_files=len(records),
                original_forced_helper=helper,current_frozen_sdk_git_clean=True,current_reader_sdk_namespace_unchanged=True,
                sdk_namespace=ns,generated_index=proof['generated_index'],
                source_artifacts_available_for_future_native_admission=True,actual_native_and_positive_M4_Cal_controls_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert rec(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_joint_calibration_closed_source_review_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'joint-calibration376-closed-review-job-03',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job
        if not (OUT/'verification.json').is_file():raise RuntimeError('reader_worker_has_no_final_verification; preserve original job outcome')
        state['verification']=dict(path=str(OUT/'verification.json'),**rec(OUT/'verification.json'))
        state['complete']=job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'] and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
