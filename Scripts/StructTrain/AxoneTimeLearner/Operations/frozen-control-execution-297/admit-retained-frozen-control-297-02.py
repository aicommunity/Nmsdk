"""Keep passed18 and the failed owner; qualify only the new metadata boundary."""
import ast
import hashlib
import importlib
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
OWN=C/'frozen-control297-source-02'
OWNER=C/'frozen-control297-owner-02'
REVIEW=D/'Reviews/frozen-control297-source-02'
OLD=D/'Reviews/frozen-control297-source-01'
OLD_ROOT='da5fac3e4f7aa339f0616ab59aeed369e43ae860'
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


def git(*args):return subprocess.check_output([str(GIT),'-C',str(CACHE),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def expected_refusal(job,stderr,path):
    assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1 and job['all_processes_closed'] and not job['descendants_terminated']
    assert len(stderr)<=65536 and b'FileNotFoundError' in stderr
    plain=str(path).encode('ascii');escaped=repr(str(path))[1:-1].encode('ascii')
    assert plain in stderr or escaped in stderr


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_frozen_control_execution_source_qualification',finished=False,complete=False,models_executed=False,
        previous_tests_repeated=False,compiler_repeated=False,native_processes_stopped=False,
        runtime_1plus10_qualified=False,metadata_handoff_performed=False,full_P8_accepted=False,
        original_negative_owner_promoted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        package=own['pack'];path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as f:
            loaded=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert loaded.returncode==0
        old_owner_path=C/'frozen-control297-owner-01/result.json';old_owner=read(old_owner_path);old_proof=read(OLD/'verification.json')
        protected={str(p):record(p) for p in (old_owner_path,OLD/'verification.json',OLD/'source-tests.log',OLD/'unqualified-cli-job/result.json',OLD/'unqualified-cli-job/stderr.log')}
        assert old_owner['finished'] and not old_owner['complete'] and old_owner['owned_job']['all_processes_closed'] and old_owner['owned_job']['returncode']==1
        assert old_owner['verification']==dict(path=str(OLD/'verification.json'),**record(OLD/'verification.json'))
        assert record(OLD/'verification.json')['sha256']=='4c962472cab0ca5061ec2eb31f30619abba89e673504a9fa5f9115d484c7f330'
        assert old_proof['source_tests']==dict(tests_run=18,failures=0,errors=0,skipped=0) and 'UnicodeDecodeError' in old_proof['error']
        expected_refusal(read(OLD/'unqualified-cli-job/result.json'),(OLD/'unqualified-cli-job/stderr.log').read_bytes(),OLD/'verification.json')
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        assert git('ls-tree','-r','-z',own['root_commit'],'--','Tests/Integration')==git('ls-tree','-r','-z',OLD_ROOT,'--','Tests/Integration')
        source=REVIEW/'source';rows=[]
        for name in own['files']:
            raw=git('show',own['root_commit']+':'+name);ast.parse(raw,filename=name)
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            rows.append(dict(workspace_path=name,**record(target)))
        assert (source/own['workspace_path']).read_bytes()==Path(__file__).read_bytes()
        # All runtime implementation is byte-identical except the three declared
        # new qualification locations. Tested pure functions are identical too.
        runtime_names=('frozen_m4_control_metadata.py','frozen_m4_control_group.py','run_frozen_m4_control_slot.py','Run-Server15FrozenM4Controls.py','test_frozen_m4_control_execution.py')
        for name in runtime_names:assert (source/SCRIPTS/name).read_bytes()==git('show',OLD_ROOT+':'+SCRIPTS+name)
        old=git('show',OLD_ROOT+':'+SCRIPTS+'frozen_m4_control_execution.py')
        expected=old.replace(b"OWN=C/'frozen-control297-source-01'",b"OWN=C/'frozen-control297-source-02'").replace(
            b"REVIEW=D/'Reviews/frozen-control297-source-01'",b"REVIEW=D/'Reviews/frozen-control297-source-02'").replace(
            b"frozen-control297-owner-01/result.json",b"frozen-control297-owner-02/result.json")
        actual=(source/SCRIPTS/'frozen_m4_control_execution.py').read_bytes();assert actual==expected
        old_functions={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
        new_functions={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(actual).body if isinstance(n,ast.FunctionDef)}
        assert {k:v for k,v in old_functions.items() if k!='context'}=={k:v for k,v in new_functions.items() if k!='context'}
        sys.path.insert(0,str(source/SCRIPTS));e=importlib.import_module('frozen_m4_control_execution')
        assert Path(e.__file__).resolve()==(source/SCRIPTS/'frozen_m4_control_execution.py').resolve()
        assert e.OWN==OWN and e.REVIEW==REVIEW and record(e.PREPARED)==e.PLAN_RECORD
        e.g.external_protocol_valid(e.g.PROTOCOL,e.g.h.TEST)
        prepared=e.plan(read(e.PREPARED),own['root_commit']);previous=read(OLD/'plan.json')
        previous['dispatcher_producer_root']=own['root_commit'];assert prepared==previous
        save(REVIEW/'plan.json',prepared)
        reserved=[]
        for name in e.NAMES:
            suffix=e.labels(name);attempt='ngc-2d04abb4-'+suffix+'-01'
            reserved.extend((D/'NativeChecks'/attempt,D/'Seals'/attempt,D/'Runtime'/('ngc-2d04abb4-'+suffix),D/'Reservations/MainDisk'/(attempt+'.json')))
        reserved.append(D/'Experiments'/e.EXECUTION);assert not any(p.exists() for p in reserved)
        entry=source/SCRIPTS/'Run-Server15FrozenM4Controls.py'
        with OwnedWorker(python=sys.executable,entry=entry,
            arguments=['--sequence-owner',str(C/'native-sequence288-owner-01/result.json'),'--expected-sequence-root','35ee1a4c2909782d3baa9004df34222483933b04'],
            output=REVIEW/'unqualified-cli-job',memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=120) as owned:job=owned.wait()
        expected_refusal(job,(REVIEW/'unqualified-cli-job/stderr.log').read_bytes(),REVIEW/'verification.json')
        assert not any(p.exists() for p in reserved)
        try:e.authorize_boundary(C/'native-sequence288-owner-01/result.json','35ee1a4c2909782d3baa9004df34222483933b04');state['actual_old_boundary_currently_admitted']=True
        except ValueError as error:state['actual_old_boundary_refusal']=str(error)
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        assert all(record(p)==v for p,v in protected.items())
        state.update(complete=True,producer_root=own['root_commit'],source_records=rows,ast_files=len(rows),all_five_sdks_unchanged=True,
            source_tests=old_proof['source_tests'],source_tests_reused_not_repeated=True,source_tests_origin=dict(path=str(OLD/'verification.json'),**record(OLD/'verification.json')),
            metadata_checks=dict(new_qualification_location_bound=True,new_cli_rejected_before_outputs=True),original_negative_owner=dict(path=str(old_owner_path),**record(old_owner_path)),
            unchanged_runtime_functions_checked=True,old_cli_refusal_independently_read=True,new_metadata_location_cli_rejected=True,
            unqualified_cli_owned_job=job,proposed_execution_plan=record(REVIEW/'plan.json'),original_attempts_tickets_runtimes_created=False,
            source_execution_adapter_accepted=True,runtime_execution_requires_bin_publication_and_reserved_pipeline=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_frozen_control_execution_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/frozen-control297-job-02',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=1800) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(REVIEW/'verification.json');state['verification']=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
