"""First genuine P8 TrainCal (25ms,r1,matrix7), then seal/account, no Test.

Uses accepted494 candidates and491 runtime. A physical permanent claim prevents
retraining for publication, reader failures, branch names or metadata changes.
All Native assertions, acquisition, export and scientific reading stay separate.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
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
OWN=C/'p8-scientific495-source-01'
OWNER=C/'p8-scientific495-owner-01'
JOB=C/'p8-scientific495-native-job-01'
ATTEMPT='p8-scientific495-span25-r01-seq-01'
CASE='p8s_span25_r01_same_o7_uniform_managed_seq'
PHYSICAL='aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d'
OUT=D/'NativeChecks'/ATTEMPT
CLAIM=D/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json'
PUB_BIN='58c0638f3e2a025b826a6248a0f519985db19c8f'
PUB_ROOT='d8b18549b85d29e0c9f2857d27f9019f42f4e1b7'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'


def need(condition,reason):
    if not condition:raise ValueError('P8_scientific495_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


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
    need(os.name=='nt','windows_server_only')
    import socket
    need(socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_scientific495_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_first_scientific495_TrainCal',schema_version=1,cases=[CASE],expected_test_ids=[ID],physical_execution_sha256=PHYSICAL,
        candidate_publication_root=PUB_ROOT,candidate_publication_bin=PUB_BIN,compiler_allowed=False,training_allowed=True,calibration_allowed=True,
        independent_Test_allowed=False,scientific_reading_complete=False,full_P8_accepted=False,P7_results_required=False,
        automatic_native_retry_allowed=False,maximum_train_windows=128,fresh_joint_windows=1,maximum_Cal_windows=51,maximum_total_root_samples=5400180,
        reserved_bytes=8*GIB,maximum_archive_bytes=8*GIB,maximum_archive_files=50000,aggregate_first_seven_TrainCal_bytes=56*GIB,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)), 'published_scope')
    need(re.fullmatch('[a-z][a-z0-9-]{1,95}',ATTEMPT) and re.fullmatch('[a-z0-9_]+',CASE),'actual_capacity_identity_grammar')
    entry=C/'p8-bind494-source-01/prepare-runtime-candidates494.py'
    need(entry.read_bytes()==blob('605eb4723f8e25b6813b0076841d274a96f457f4',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind494/prepare-runtime-candidates494.py'),'qualified494_body')
    retained=load('P8_scientific495_retained494',entry);_,_,constructor,lifecycle,old=retained.declaration()
    sys.path.insert(0,str(retained.OWN))
    for name in ('p8_common_input_panels','p8_training_input_bindings','p8_joint_calibration','p8_independent_evaluation','p8_private_scientific_case'):
        load(name,retained.OWN/(name+'.py'))
    binder=load('p8_scientific_runtime_binding',retained.OWN/'p8_scientific_runtime_binding.py')
    lifecycle.OUT=OUT;lifecycle.CLAIM=CLAIM
    limits=dict(old);limits.update(native_limits=p['native_limits'],primary_limits=p['primary_limits'],reserved_bytes=p['reserved_bytes'],
        maximum_archive_bytes=p['maximum_archive_bytes'],maximum_archive_files=p['maximum_archive_files'])
    return own,p,retained,constructor,lifecycle,limits,binder


def candidate_ready(retained,constructor,lifecycle,binder):
    original=read(retained.OUT/'verification.json');closed=read(retained.JOB/'result.json');owner=read(retained.OUT/'owner.json')
    need(natural(closed) and closed==owner and closed['process_times']['creation_filetime']=='134413733969082005' and
        closed['process_times']['exit_filetime']=='134413734194548726' and closed['job_name']=='Local\\AxoneWorker-61d3bc56-2384-4e0a-a522-6c9792f16bea','actual_closed494')
    need(record(retained.OUT/'verification.json')==dict(bytes=977,sha256='eb5bb6fe9487bc46a9eb05807c411308bf00e911458fbba97002d8a581b1101b') and
        original['complete'] is original['finished'] is True and original['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0) and
        original['generated_files']==9 and original['generated_bytes']==253809 and original['second_generation_byte_identical'] is True,'actual494_qualification')
    path=C/'p8-bind494-publication-01/git-transport-readback.json'
    need(record(path)==dict(bytes=1216,sha256='7998814b992c895e6f46058aae83a7b7e8ff7cdc090589444be8f02309d517bc'),'exact_actual_Git_readback')
    publication=read(path);need(publication['complete'] is True and publication['producer_root']==PUB_ROOT and publication['producer_bin']==PUB_BIN and
        publication['catalog']['files']==9 and publication['catalog']['git_tree_lines_sha256']=='73a4c5ecff52910b9ab164604c42d6e847fedc0b94a6e8e4ea2593e1649acea1','published_candidate_catalog')
    raw=blob(PUB_BIN,binder.BASE+CASE+'.json',CACHE/'Bin');candidate=binder.training.read(raw)
    source_ref=candidate['source_case_record'];source=retained.read(source_ref['path'])
    need(retained.ref(source_ref['path'])==source_ref,'actual_source_case')
    def load_ref(row):
        need(retained.ref(row['path'])==row,'actual_parent_reference');return binder.training.read(Path(row['path']).read_bytes())
    inputs=read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
    def load_input(name):
        need(name in inputs and record(retained.OLD_INPUTS/name)==inputs[name],'actual_historical_input');return (retained.OLD_INPUTS/name).read_bytes()
    binder.validate_candidate(candidate,source,candidate['actual_runtime_authority'],load_ref,load_input,source_ref)
    need(candidate['id']==CASE and candidate['planned_physical_execution_sha256']==PHYSICAL and
        candidate['maximum_total_root_samples']==5400180 and candidate['training_binding']['receiver_targets'][0]['target_sample_id']=='matrix_7','exact_first_scientific_case')
    manifest=constructor.artifact_ready(lifecycle)
    need(manifest['runtime_fingerprint']==binder.FINGERPRINT,'same_runtime')
    return raw,candidate,manifest


def case_worker(own,p,retained,constructor,lifecycle,limits,binder):
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_server15_native_gate',schema_version=1,execution_scope='P8_first_private_scientific_TrainCal',
        expected_cases=1,selected_test_id=ID,execution_node='AQUA3060',complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,
        training_requested=True,calibration_requested=True,classification_requested=False,independent_TrainCal_reading_complete=False,
        full_P8_accepted=False,scientific_verdict=None,physical_execution_sha256=PHYSICAL)
    slot=monitor=None
    try:
        raw,candidate,manifest=candidate_ready(retained,constructor,lifecycle,binder)
        (OUT/'published-candidate.json').write_bytes(raw);save(OUT/'source-protocol.json',p)
        need(not CLAIM.parent.exists(),'physical_TrainCal_already_claimed_no_retry')
        pool=lifecycle.DiskCapacity(limits['capacity_registry']);need(pool.capability['storage_id']==limits['archive_id'] and
            pool.capability['volume_serial']==limits['volume_serial'] and Path(pool.capability['disk_root']).resolve()==D,'same_actual_capacity')
        with pool.transaction() as db:amounts=pool.quantities(db)
        need(amounts['capacity_bytes']-amounts['reserved_bytes']-amounts['committed_bytes']>=p['aggregate_first_seven_TrainCal_bytes'],'whole_first_seven_quantity_before_first_TrainCal')
        save(OUT/'aggregate-resource-preflight.json',dict(quantities=amounts,whole_first_seven_TrainCal_bytes=56*GIB,only_current_reservation_requested=8*GIB))
        slot=lifecycle.host_slot(limits,time.monotonic()+limits['maximum_host_wait_seconds']);candidate_ready(retained,constructor,lifecycle,binder)
        monitor=lifecycle.guard(limits);save(OUT/'resource-preflight.json',monitor.preflight())
        ticket=pool.reserve(ATTEMPT,CASE,limits['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex);state['capacity_ticket']=ref(ticket)
        admitted=pool.admit(ticket,case_id=CASE,root_commit=limits['compiled_base_root'],storage_id=limits['archive_id'],minimum_bytes=p['reserved_bytes'])
        condition=binder.promote(candidate,admitted,attempt_id=ATTEMPT,case_id=CASE,minimum_bytes=p['reserved_bytes'])
        save(OUT/'runtime-case.json',condition)
        archive=candidate['actual_runtime_authority']['receiver_archive'];need(record(archive['path'])=={k:archive[k] for k in ('bytes','sha256')},'same_full_receiver_archive')
        data=[dict(name='P8_private_train_cal_case',**ref(OUT/'runtime-case.json')),dict(name='P8_receiver_reference',**archive)]
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(constructor.ARTIFACT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=p['native_limits']['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
            process_limits={k:p['native_limits'][k] for k in ('memory_bytes','maximum_processes')},worker_lock=str(D/'Locks/native-worker.lock'),artifact_directories={},data_inputs=data)
        need(lifecycle.supported_specification(spec),'supported_data_bound_Native');lifecycle._filter_argument(spec);save(OUT/'gate-specification.json',spec)
        claim=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=1,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,producer_root=own['root_commit'],candidate_publication_bin=PUB_BIN,
            runtime_fingerprint=manifest['runtime_fingerprint'],capacity_admission=admitted,data_inputs=data,
            automatic_native_retry_allowed=False,independent_Test_available_to_training=False,actual_parent_archive=None,full_P8_accepted=False)
        CLAIM.parent.mkdir(parents=True,exist_ok=False);lifecycle.persist_claim(claim);lifecycle.copy_new(CLAIM,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=record(CLAIM),actual_runtime_case=ref(OUT/'runtime-case.json'))
        gate=lifecycle.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_Native_closure')
        candidate_ready(retained,constructor,lifecycle,binder);need(record(CLAIM)==record(OUT/'first-native-claim.json'),'unchanged_physical_claim')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',source_runtime_unchanged=True,
            native_whole_attempt_seconds=process['wall_seconds'],actual_export_manifest_exists=(OUT/'native-gate/native/P8ScientificTrainCal/export-manifest.json').is_file(),
            independent_Test_executed=False)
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


def seal_worker(lifecycle,limits):
    closed=read(OWNER/'native-job.json');need(closed['all_processes_closed'],'actual_case_worker_closed')
    save(OUT/'whole-worker-job.json',closed);lifecycle.copy_new(OWN/'source.json',OUT/'execution-source.json');lifecycle.copy_new(OWN/'protocol.json',OUT/'execution-protocol.json')
    for row in read(OWN/'source.json')['files']:lifecycle.copy_new(OWN/row['name'],OUT/('execution-'+row['name']))
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
    args=dict(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        lifecycle.archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT))
        lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=ref(pointer),independent_scientific_reading_complete=False))
    return 0


def main():
    own,p,retained,constructor,lifecycle,limits,binder=declaration()
    if sys.argv[1:]==['--case-worker']:return case_worker(own,p,retained,constructor,lifecycle,limits,binder)
    if sys.argv[1:]==['--seal']:return seal_worker(lifecycle,limits)
    need(not sys.argv[1:] and not OWNER.exists(),'first_scientific_controller');OWNER.mkdir()
    state=dict(complete=False,finished=False,independent_TrainCal_reading_complete=False,independent_Test_executed=False,full_P8_accepted=False)
    api=load('P8_scientific495_bounded_query',OWN/'bounded_windows_job_membership.py')
    def run(arguments,output,memory_bytes,processes,seconds):
        observations=[]
        with lifecycle.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
            memory_bytes=memory_bytes,maximum_processes=processes,maximum_wall_seconds=seconds) as job:
            api.install(job,observations);closed=job.wait()
        save(output/'bounded-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
        return closed
    try:
        candidate_ready(retained,constructor,lifecycle,binder)
        closed=run(['--case-worker'],JOB,8*GIB,32,14640);state['native_job']=closed;save(OWNER/'native-job.json',closed)
        need(closed['all_processes_closed'],'case_job_still_open');result=read(OUT/'result.json');state['native_checks_passed']=result['native_checks_passed']
        sealed=run(['--seal'],C/'p8-scientific495-seal-01',2*GIB,16,1800);state['seal_job']=sealed;need(natural(sealed),'seal_failed_TrainCal_preserved')
        seal=read(C/'p8-scientific495-seal-01/verification.json');state['pointer']=seal['pointer']
        if result.get('capacity_ticket') is not None:
            ticket=lifecycle.bound(result['capacity_ticket']);pointer=lifecycle.bound(seal['pointer'])
            state['capacity_settlement']=lifecycle.DiskCapacity(limits['capacity_registry']).commit_closed(ticket['token'],pointer['total_bytes'],pointer);state['quantity_settled']=True
        need(natural(closed) and result['complete'] and result['native_checks_passed'],'TrainCal_failed_no_automatic_retraining')
        state.update(complete=True,acquisition_and_sealing_complete=True,actual_export_manifest_exists=result['actual_export_manifest_exists'],
            native_whole_attempt_seconds=result['native_whole_attempt_seconds'],independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
