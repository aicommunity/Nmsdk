"""Read sealed505 refusal before Cal; no models, compiler or new claim.

Establish the exact failed source boundary before authorizing a separately
reviewed continuation. First505 claim and failed primary data remain intact.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-boundary506-source-01'
OUT=D/'Reviews/p8-cal505-boundary506-01'
JOB=C/'p8-boundary506-job-01'
PRIMARY=D/'NativeChecks/p8-cal505-span25-r01-seq-01'
ID='AxoneP8ScientificTrainCal.ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp'
PHYSICAL='621a326a3a03d365bb46f133bfe3d2a513d12fc8d81b0134066d5b2e252888f8'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_boundary506_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job,code=0):
    return job['execution']==('completed' if code==0 else 'process_error') and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==code and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_boundary506_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_precal_refusal506_boundary_reading',schema_version=1,actual_attempt='p8-cal505-span25-r01-seq-01',
        expected_Native_error='invalid_axone_lineage: role',expected_Cal_windows=0,expected_model_calculations=0,
        compiler_allowed=False,models_allowed=False,new_claim_allowed=False,old_first_claim_mutation_allowed=False,
        repaired_CPP_not_compiled=True,full_P8_accepted=False,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),
        'published_scope')
    entry=C/'p8-cal505-source-01/run-retained-cal505.py'
    need(entry.read_bytes()==blob('b287edfcf5121e741dee9eb99d5c5467e742f853',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal505/run-retained-cal505.py'),'original505_body')
    retained=load('P8_boundary506_immutable505',entry);_,_,lifecycle,limits=retained.declaration()
    return own,p,retained,lifecycle,limits


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,new_claim_created=False,full_P8_accepted=False)
    try:
        own,p,retained,lifecycle,limits=declaration();owner=read(C/'p8-cal505-owner-01/result.json');case=read(PRIMARY/'result.json')
        need(owner['finished'] is True and owner['complete'] is False and owner['native_checks_passed'] is False and
            owner['quantity_settled'] is True and natural(owner['preparation_job']) and natural(owner['native_job']) and natural(owner['seal_job']) and
            case['complete'] is True and case['native_launch_consumed'] is True and case['native_checks_passed'] is False,
            'closed505_case_seal_and_quantity')
        actors=[(C/'p8-cal505-native-job-01',16772,'134413826827040087','134413827070275829','Local\\AxoneWorker-0806e531-4bc5-43ed-8bcc-5704e8507f08',0),
            (PRIMARY/'native-gate/process',13964,'134413826965798113','134413826986486200','Local\\TimeLearner-572fe877-b4b0-4448-b83f-a818e8bddf35',1)]
        for root,pid,created,exited,job,code in actors:
            result,identity,request=[read(root/name) for name in ('result.json','owned-process.json','request.json')]
            need(natural(result,code) and identity['pid']==pid and identity['creation_filetime']==result['process_times']['creation_filetime']==created and
                result['process_times']['exit_filetime']==exited and identity['job_name']==request['job_name']==result['job_name']==job,'exact_closed505_actor')
        pointer=owner['pointer'];need(record(pointer['path'])=={k:pointer[k] for k in ('bytes','sha256')},'actual505_pointer')
        args=SimpleNamespace(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],
            maximum_files=limits['maximum_archive_files'],verify_pointer=Path(pointer['path']))
        with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(args)
        study_root=PRIMARY/'native-gate/native/P8ScientificCalContinuation';study=read(study_root/'study.json')
        need(study['kind']=='axone_p8_retained_training_Cal_continuation' and study['complete'] is False and
            study['error']==p['expected_Native_error'] and study['artifacts']==[] and
            study['Train_reexecuted'] is study['independent_Test_executed'] is study['scientific_P8_complete'] is False and
            {q.name for q in study_root.iterdir()}=={'study.json'} and
            not (PRIMARY/'native-gate/native/P8ScientificCalStore').exists(),'failure_before_case_json_and_Cal_constructor')
        cases=list(ET.parse(PRIMARY/'native-gate/native.xml').iter('testcase'))
        need(len(cases)==1 and cases[0].get('classname')+'.'+cases[0].get('name')==ID and
            list(cases[0].iter('failure')) and not list(cases[0].iter('skipped')),'actual_selected_failed_entry')
        old_cpp=D/'Reviews/p8-cal-continuation501-build-01/source'/CPP
        raw=old_cpp.read_bytes();need(raw==blob('1ebf5cdfd92a62201c40d556b34b4064e543078a',CPP),'exact_compiled_failed_source')
        text=raw.decode();entry=text[text.index('TEST_F(AxoneP8ScientificTrainCal, ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain)'):]
        need(entry.index('RestoreRetained()')<entry.index('files->Json("case.json"')<entry.index('Calibrate()') and
            'Train();' not in entry and text.count('{"role","retained_Train_rest_reconstruction"}')==1,'unique_precal_failed_source_boundary')
        fixed=(OWN/Path(CPP).name).read_text(encoding='utf-8');need('{"role","retained_Train_rest_reconstruction"}' not in fixed and
            'files->Json("restored-physics.json"' in fixed,'source_repair_and_pre_export_diagnostics')
        claim_path=D/'PrimaryClaims/P8CalContinuations'/PHYSICAL/'first-native-claim.json';claim=read(claim_path);grant=read(PRIMARY/'Cal-only-admission.json')
        preparation=lifecycle.bound(owner['preparation']);need(preparation['complete'] is True and
            preparation['physical_Cal_sha256']==case['physical_Cal_sha256']==claim['physical_execution_sha256']==grant['physical_Cal_sha256']==PHYSICAL and
            record(claim_path)==record(PRIMARY/'first-native-claim.json') and claim['automatic_native_retry_allowed'] is False and
            claim['runtime_fingerprint']==grant['runtime_fingerprint']=='5636c1f48ad1c0bb33c1a1ce96107134cdba570a7cbe6c3cc8e53e83920d69f5',
            'same_permanent_Cal_claim_preserved')
        proof=dict(complete=True,kind='axone_p8_sealed_pre_Cal_refusal',schema_version=1,actual_attempt='p8-cal505-span25-r01-seq-01',
            physical_Cal_sha256=PHYSICAL,first_claim=ref(claim_path),sealed_pointer=pointer,original_Native_error=study['error'],
            compiled_source=ref(old_cpp),selected_entry=ID,actual_Native_result=ref(PRIMARY/'native-gate/process/result.json'),
            actual_case_owner=ref(C/'p8-cal505-owner-01/result.json'),actual_failed_study=ref(study_root/'study.json'),
            Cal_windows=0,Cal_model_calculations=0,Cal_not_entered_proven=True,
            boundary_basis='sealed empty study and absent Cal store; original selected entry calls Cal only after case.json; unique invalid pre-Cal lineage field',
            original_Train_reexecuted=False,original_first_claim_modified=False,structured_restored_physics_witness_available=False,
            no_current_continuation_execution_authority=True,new_runtime_and_explicit_continuation_record_required=True,full_P8_accepted=False)
        save(OUT/'unstarted-Cal505-proof.json',proof)
        with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(args)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],Cal_windows=0,Cal_model_calculations=0,
            original_first_claim_preserved=True,proof=ref(OUT/'unstarted-Cal505-proof.json'),repaired_CPP_compiled=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_read_only_boundary');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_boundary506_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
