"""First cold construction1/2/4/8/16 after491; no Calculate, Train or Test.

Reuse accepted native lifecycle, isolate outputs, seal/account before reading.
The immutable semantic claim prohibits automatic repetitions after a launch.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-symmetric493-source-01'
OWNER=C/'p8-symmetric493-owner-01'
JOB=C/'p8-symmetric493-native-job-01'
OUT=D/'NativeChecks/p8-symmetric493-01'
ARTIFACT=D/'Reviews/p8-scientific491-artifact-01'
CLAIM=D/'PrimaryClaims/P8PrivateSymmetricM4V1/first-native-claim.json'
ATTEMPT='p8-symmetric493-01';CASE='p8_private_symmetric_m4_v1'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3
ID='AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/private-scientific-source-v1/M4-symmetric-builder-inputs.json'
INPUT_BIN='0e1e6a700ec7088427101063e55c757a59687312'
SOURCE491='2167762ac792aa938c12cf09924e552d2e57dca7'
SOURCE484='3230ca41b5f4f373bbf12b32a4cc1eb8ca718e6d'


def need(value,reason):
    if not value:raise ValueError('P8_symmetric493_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_symmetric493_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_symmetric493_native_protocol',schema_version=1,expected_test_ids=[ID],receiver_counts=[1,2,4,8,16],M=4,
        requires_actual_closed492_nonexecution=True,capacity_case_id=CASE,
        input_bin_commit=INPUT_BIN,input_config=CONFIG,runtime_admission_source_root=SOURCE491,
        compiler_allowed=False,model_construction_allowed=True,model_calculations_allowed=False,training_allowed=False,
        calibration_allowed=False,independent_Test_allowed=False,automatic_native_retry_allowed=False,full_P8_accepted=False,
        P7_results_required=False,maximum_artifact_wait_seconds=3600,reserved_bytes=256*MIB,maximum_archive_bytes=256*MIB,
        maximum_archive_files=50000,native_limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=300)), 'published_scope')
    entry=C/'p8-native484-source-01/run-historical-native484.py'
    need(entry.read_bytes()==blob(SOURCE484,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-native484/run-historical-native484.py'),'qualified_native_lifecycle')
    lifecycle=load('P8_symmetric493_qualified484',entry);_,old=lifecycle.initialize()
    lifecycle.OUT=OUT;lifecycle.CLAIM=CLAIM
    # Existing limits, resource guards, capacity registry and archive identity.
    need(old['reserved_bytes']==p['reserved_bytes'] and old['native_limits']==p['native_limits'],'same_native_resource_policy')
    return own,p,lifecycle,old


def artifact_ready(lifecycle):
    owner=read(ARTIFACT/'owner.json');result=read(C/'p8-artifact491-job-01/result.json')
    identity=read(C/'p8-artifact491-job-01/owned-process.json');request=read(C/'p8-artifact491-job-01/request.json')
    need(natural(owner) and owner==result and identity['pid']==14672 and
        identity['creation_filetime']==result['process_times']['creation_filetime']=='134413715403532641' and
        identity['job_name']==request['job_name']==result['job_name']=='Local\\AxoneWorker-9202a8d5-0737-44f5-a80b-d853f13df917','actual_closed491')
    proof=read(ARTIFACT/'verification.json')
    need(proof['complete'] is proof['finished'] is True and proof['producer_root']==SOURCE491 and proof['materialized_git_blobs']==647 and
        proof['linked_objects']==96 and proof['compiled489_units']==2 and proof['repeated_codegen_units']==0 and
        ID in proof['required_linked_ids'] and proof['models_executed'] is proof['compiler_executed'] is proof['executable_invoked'] is False and
        proof['base_sdk_unchanged'] is proof['backend_contract_checked'] is proof['qt_conf_bound_in_flags'] is True,'runtime_artifact_admission')
    protected=lifecycle.bound(proof['protected_inputs']);need(all(record(path)==ref for path,ref in protected.items()),'protected_runtime_inputs')
    manifest=lifecycle.bound(proof['runtime_manifest']);need(manifest['runtime_fingerprint']==proof['runtime_fingerprint'] and
        manifest['build_flags']['role']=='axon_P8_scientific_traincal_and_evaluation_scoped_extension','runtime_role')
    lifecycle.verify_runtime(manifest);lifecycle.check_windows_backend(manifest,lifecycle.file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
    need(lifecycle.source_closure(SDK)==manifest['source_closure'],'unchanged_sdk')
    return manifest


def previous_not_started(lifecycle,old):
    """Affirm actual closed492 refusal and no allocation, not PID absence."""
    previous=D/'NativeChecks/p8-symmetric492-01'
    result=read(previous/'result.json');controller=read(C/'p8-symmetric492-owner-01/result.json')
    need(result['finished'] is True and result['complete'] is False and result['native_launch_consumed'] is False and
        'main_capacity_attempt_identity' in result['error'] and result.get('capacity_ticket') is None and
        controller['finished'] is True and controller['complete'] is False,'original492_preallocation_refusal')
    actors=[('p8-symmetric492-native-job-01',11740,'134413722165130537','134413722285604295','8829a0f5-851b-4fed-8f29-92a4c2f0edc7'),
            ('p8-symmetric492-seal-01',1916,'134413722285812542','134413722303767568','07201c1a-2aac-4aaf-8fe0-b8c8163a3d34')]
    for name,pid,created,exited,guid in actors:
        job=C/name;closed,identity,request=[read(job/member) for member in ('result.json','owned-process.json','request.json')]
        need(closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and closed['validity']=='valid' and
            closed['execution']=='process_error' and closed['returncode']==1 and identity['pid']==pid and
            identity['creation_filetime']==closed['process_times']['creation_filetime']==created and
            closed['process_times']['exit_filetime']==exited and identity['job_name']==request['job_name']==closed['job_name']=='Local\\AxoneWorker-'+guid,
            'actual_closed492_native_or_seal_actor')
    # Read-only query of exactly the failed attempt. No settlement/release.
    uri=(Path(old['capacity_registry'])/'capacity.sqlite3').resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(uri,uri=True,timeout=10) as db:
        db.execute('PRAGMA query_only=ON')
        count=db.execute('SELECT COUNT(*) FROM allocations WHERE attempt_id=?',('p8-symmetric492-01',)).fetchone()[0]
    need(count==0 and not (D/'Reservations/MainDisk/p8-symmetric492-01.json').exists() and
        not (previous/'native-gate').exists() and not CLAIM.parent.exists(),'affirmed492_no_allocation_or_native_claim')
    # Fail before reservation if the new identifiers ever violate the real API.
    import re
    need(re.fullmatch('[a-z][a-z0-9-]{1,95}',ATTEMPT) and re.fullmatch('[a-z0-9_]+',CASE),'new_capacity_identity_grammar')
    return dict(previous_attempt='p8-symmetric492-01',actual_closed_actors=2,allocation_rows=count,
        native_launch_consumed=False,old_primary_modified=False,old_quantity_settled=False,
        old_case=dict(path=str(previous/'result.json'),**record(previous/'result.json')))


def case_worker(own,p,lifecycle,old):
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_server15_native_gate',schema_version=1,
        execution_scope='P8_cold_symmetric_construction',expected_cases=1,selected_test_id=ID,execution_node='AQUA3060',
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,
        model_construction_allowed=True,physical_calculations=0,training_requested=False,calibration_requested=False,
        classification_requested=False,full_P8_accepted=False,scientific_verdict=None)
    slot=monitor=None
    try:
        save(OUT/'previous492-not-started.json',previous_not_started(lifecycle,old))
        manifest=artifact_ready(lifecycle);raw=blob(INPUT_BIN,CONFIG,CACHE/'Bin');source=json.loads(raw)
        need(source['kind']=='axone_p8_symmetric_build_recipes' and source['runtime_execution_allowed'] is False and
            source['model_calculations_allowed'] is False and [r['receiver_count'] for r in source['cases']]==[1,2,4,8,16],'published_source_recipes')
        # A separate runtime envelope grants only construction. Original source
        # bytes and all five physical recipes remain unchanged and are retained.
        source_path=OUT/'source-recipes.json';source_path.write_bytes(raw)
        packet=dict(source);packet.update(runtime_execution_allowed=True,authority=dict(producer_root=own['root_commit'],
            runtime_fingerprint=manifest['runtime_fingerprint'],source_recipe=dict(bin_commit=INPUT_BIN,workspace_path=CONFIG,**record(source_path)),
            model_construction_allowed=True,model_calculations_allowed=False,semantic_case=CASE))
        save(OUT/'runtime-recipes.json',packet)
        references=[r['physical_and_algorithm_parameters']['receiver_reference'] for r in source['cases']]
        need(all(r==references[0] for r in references),'same_P5_reference_for_all_receivers')
        relative=Path(references[0]['archive_relative']);need(not relative.is_absolute() and '..' not in relative.parts,'reference_relative_path')
        reference=D/relative;need(record(reference)['sha256']==references[0]['archive_sha256'],'exact_P5_reference_archive')
        data=[dict(name='P8_private_build_cases',path=str(OUT/'runtime-recipes.json'),**record(OUT/'runtime-recipes.json')),
              dict(name='P8_receiver_reference',path=str(reference),**record(reference))]
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ARTIFACT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=300,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=2*GIB,maximum_processes=16),worker_lock=str(D/'Locks/native-worker.lock'),artifact_directories={},data_inputs=data)
        need(lifecycle.supported_specification(specification),'supported_schema8_data');lifecycle._filter_argument(specification)
        save(OUT/'gate-specification.json',specification);save(OUT/'source-protocol.json',p)
        need(not CLAIM.parent.exists(),'semantic_constructor_already_claimed_no_retry')
        pool=lifecycle.DiskCapacity(old['capacity_registry']);need(pool.capability['storage_id']==old['archive_id'] and
            pool.capability['volume_serial']==old['volume_serial'] and Path(pool.capability['disk_root']).resolve()==D,'same_data_capacity')
        with pool.transaction() as db:amounts=pool.quantities(db)
        need(amounts['capacity_bytes']-amounts['reserved_bytes']-amounts['committed_bytes']>=p['reserved_bytes'],'quantity_budget')
        slot=lifecycle.host_slot(old,time.monotonic()+old['maximum_host_wait_seconds']);artifact_ready(lifecycle)
        monitor=lifecycle.guard(old);save(OUT/'resource-preflight.json',monitor.preflight())
        ticket=pool.reserve(ATTEMPT,CASE,old['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex)
        state['capacity_ticket']=dict(path=str(ticket),**record(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=old['compiled_base_root'],storage_id=old['archive_id'],minimum_bytes=p['reserved_bytes'])
        claim=dict(kind='axone_P8_symmetric_M4_first_native_claim',schema_version=1,semantic_case=CASE,receiver_counts=p['receiver_counts'],
            M=4,producer_root=own['root_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],capacity_admission=admitted,
            data_inputs=data,automatic_native_retry_allowed=False,model_calculations_allowed=False,actual_model_freeze_attested=False)
        CLAIM.parent.mkdir(parents=True,exist_ok=False);lifecycle.persist_claim(claim);lifecycle.copy_new(CLAIM,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=record(CLAIM))
        gate=lifecycle.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_native_closure')
        artifact_ready(lifecycle);need(record(CLAIM)==record(OUT/'first-native-claim.json'),'unchanged_claim')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',source_runtime_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        if slot is not None:
            try:slot.__exit__(None,None,None)
            except Exception:state.update(complete=False,slot_release_error=traceback.format_exc())
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(OUT/'result.json',state)
    return 0 if state['complete'] else 1


def seal_worker(lifecycle,old):
    closed=read(OWNER/'native-job.json');need(closed['all_processes_closed'],'actual_case_worker_closed')
    save(OUT/'whole-worker-job.json',closed);lifecycle.copy_new(OWN/'source.json',OUT/'execution-source.json')
    lifecycle.copy_new(OWN/'protocol.json',OUT/'execution-protocol.json')
    for row in read(OWN/'source.json')['files']:lifecycle.copy_new(OWN/row['name'],OUT/('execution-'+row['name']))
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
    args=dict(data_root=D,archive_id=old['archive_id'],maximum_bytes=old['maximum_archive_bytes'],maximum_files=old['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        lifecycle.archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT))
        lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=dict(path=str(pointer),**record(pointer)),physical_calculations=0))
    return 0


def reader_worker(lifecycle):
    result=read(OUT/'result.json');need(result['complete'] is result['native_checks_passed'] is True,'native_assertions_passed')
    native=OUT/'native-gate/native/P8ScientificBuild';study=read(native/'study.json');source=read(OUT/'source-recipes.json')
    reader=load('P8_symmetric493_independent_reader',OWN/'p8_symmetric_construction_reading.py')
    before=record(native/'study.json');reading=reader.audit(study,source);controls=reader.actual_output_fault_controls(study,source)
    need(len(controls)==6 and record(native/'study.json')==before,'actual_output_unchanged_and_six_rejections')
    save(Path.cwd()/'verification.json',dict(complete=True,reading=reading,controls=controls,controls_run=6,
        actual_native_output=dict(path=str(native/'study.json'),**before),native_replayed=False,physical_calculations=0,full_P8_accepted=False))
    return 0


def main():
    own,p,lifecycle,old=declaration()
    if sys.argv[1:]==['--case-worker']:return case_worker(own,p,lifecycle,old)
    if sys.argv[1:]==['--seal']:return seal_worker(lifecycle,old)
    if sys.argv[1:]==['--reader']:return reader_worker(lifecycle)
    need(not sys.argv[1:] and not OWNER.exists(),'fresh_constructor_controller');OWNER.mkdir()
    state=dict(complete=False,finished=False,physical_calculations=0,full_P8_accepted=False)
    api=load('P8_symmetric493_bounded_query',OWN/'bounded_windows_job_membership.py')
    def run(arguments,output,memory_bytes,processes,seconds):
        observations=[]
        with lifecycle.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
            memory_bytes=memory_bytes,maximum_processes=processes,maximum_wall_seconds=seconds) as job:
            api.install(job,observations);closed=job.wait()
        save(output/'bounded-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
        return closed
    try:
        deadline=time.monotonic()+p['maximum_artifact_wait_seconds']
        while not (ARTIFACT/'owner.json').is_file():
            need(time.monotonic()<deadline,'artifact_wait_expired_no_native');time.sleep(.5)
        artifact_ready(lifecycle)
        previous_not_started(lifecycle,old)
        closed=run(['--case-worker'],JOB,4*GIB,32,8400);state['native_job']=closed;save(OWNER/'native-job.json',closed)
        need(closed['all_processes_closed'],'native_case_job_still_open')
        result=read(OUT/'result.json');state['native_checks_passed']=result['native_checks_passed']
        sealed=run(['--seal'],C/'p8-symmetric493-seal-01',2*GIB,16,1800);state['seal_job']=sealed;need(natural(sealed),'seal_failed_native_preserved')
        seal=read(C/'p8-symmetric493-seal-01/verification.json');state['pointer']=seal['pointer']
        if result.get('capacity_ticket') is not None:
            ticket=lifecycle.bound(result['capacity_ticket']);pointer=lifecycle.bound(seal['pointer'])
            state['capacity_settlement']=lifecycle.DiskCapacity(old['capacity_registry']).commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            state['quantity_settled']=True
        need(natural(closed) and result['complete'] and result['native_checks_passed'],'constructor_failed_no_automatic_replay')
        reading=run(['--reader'],C/'p8-symmetric493-reading-01',2*GIB,16,1800);state['reader_job']=reading;need(natural(reading),'reader_failed_native_retained')
        proof=read(C/'p8-symmetric493-reading-01/verification.json');need(proof['complete'] and proof['controls_run']==6,'complete_independent_reading')
        state.update(complete=True,reader_proof=dict(path=str(C/'p8-symmetric493-reading-01/verification.json'),**record(C/'p8-symmetric493-reading-01/verification.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
