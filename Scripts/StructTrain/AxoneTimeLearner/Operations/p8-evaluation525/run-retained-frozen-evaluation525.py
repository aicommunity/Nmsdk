"""First actual frozen Evaluation, reusing successful522 preparation exactly.

Require closed zero-Native522 refusal and qualified524 file guard. No source
packet regeneration, Train, Cal, compiler or automatic scientific replay.
"""
import copy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(SDK))
OWN=C/'p8-evaluation525-source-01'
OWNER=C/'p8-evaluation525-owner-01'
JOB=C/'p8-evaluation525-native-job-01'
PREPARE=C/'p8-evaluation525-prepare-job-01'
ATTEMPT='p8-evaluation525-span25-r01-seq-01'
CASE='p8eval_span25_r01_same_o7_uniform_managed_seq'
OUT=D/'NativeChecks'/ATTEMPT
OLD=D/'NativeChecks/p8-evaluation522-span25-r01-seq-01'
OLD_OWNER=C/'p8-evaluation522-owner-01'
OLD_PREPARE=C/'p8-evaluation522-prepare-job-01'
GUARD=D/'Reviews/p8-longwall-output-guard524-01'
RETAINED=D/'Reviews/p8-frozen-evaluation522-preparation-retained-01'
PHYSICAL='28c5320d1985897af36eae71b76fc38a7233c3627b118cb6ea34f0d00abf6d20'
CLAIM=D/'PrimaryClaims/P8PostCalEvaluation'/PHYSICAL/'first-native-claim.json'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_evaluation525_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_evaluation525_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def declaration():
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_evaluation525_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        import ast
        ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_retained_frozen_evaluation525',schema_version=1,cases=[CASE],expected_test_ids=[ID],
        physical_execution_sha256=PHYSICAL,requires_closed522_zeroNative=True,reuse522_preparation_without_regeneration=True,
        qualified_guard524_proof=dict(bytes=1040,sha256='836dbf2e3ac25b7f63b65729c1fd6b4108dcd111e7466ff3f1cb89421e059645'),
        accepted_Cal511_proof=dict(bytes=1897,sha256='673c3a24061bb8e677360c2f3fa7b74514bdc21add72f9c5f69c1d5376307b16'),
        retained_packet=dict(bytes=54667,sha256='ed112da427236903e8f41687198d956dcc1114c31e8c12ff72bb4233f8ae3a56'),
        expected_windows=266,expected_fresh_imports=2,compiler_allowed=False,Train_allowed=False,Cal_allowed=False,
        independent_Test_allowed=True,full_P8_accepted=False,P7_results_required=False,automatic_native_retry_allowed=False,
        reserved_bytes=8*GIB,maximum_archive_bytes=8*GIB,maximum_archive_files=50000,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600),
        outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)),
        'published_scope')
    path=C/'p8-evaluation522-source-01/run-frozen-evaluation522.py'
    need(path.read_bytes()==blob('3e94b4e6f63b53f3fe71db4375005401aca20ca3',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-evaluation522/run-frozen-evaluation522.py'),'qualified522_context')
    parent=load('P8_evaluation525_actual522',path);context=parent.declaration()
    need(record(GUARD/'verification.json')==p['qualified_guard524_proof'],'exact_qualified524_proof')
    proof=read(GUARD/'verification.json');owner=read(GUARD/'owner.json')
    need(proof['complete'] is proof['finished'] is True and proof['producer_root']=='f0d5838d3bc70746a3d7033a9c3aa6bff9c84953' and
        proof['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0) and proof['actual_file_quota_controls']==2 and
        proof['models_executed'] is proof['compiler_executed'] is proof['Native_executed'] is False and
        proof['frozen_SDKs_unchanged'] is proof['live_controllers_unchanged'] is True and natural(owner) and
        owner==read(C/'p8-guard524-job-01/result.json') and owner['process_times']['creation_filetime']=='134414023811692195' and
        owner['process_times']['exit_filetime']=='134414024478358334' and owner['job_name']==
        'Local\\AxoneWorker-6fbde2f4-1fcc-41c4-84f8-1a3fd21ddd5c','actual_closed_qualified524')
    path=OWN/'p8_longwall_output_guard.py'
    need(path.read_bytes()==blob('f0d5838d3bc70746a3d7033a9c3aa6bff9c84953',
        'Scripts/StructTrain/AxoneTimeLearner/p8_longwall_output_guard.py'),'actual_qualified_guard_adapter_source')
    sys.path.insert(0,str(OWN));guard=load('p8_longwall_output_guard',path)
    base=Path(sys.modules[guard.OutputBudgetGuard.__module__].__file__).resolve()
    accepted_paths={SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py',
        C.parent/'nmsdk-axone-sdks/686dbaf1/Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'}
    need(base in accepted_paths and record(base)=={k:proof['original_guard'][k] for k in ('bytes','sha256')} and
        base.read_bytes()==blob('686dbaf1267f2844f9eab939038617f0e9f7ae5c',
            'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),'actual_unchanged_legacy_guard_base')
    own=dict(own,actual_legacy_guard_base=ref(base));return own,p,parent,context,guard


def closed_zero522(lifecycle,limits):
    owner=read(OLD_OWNER/'result.json');case=read(OLD/'result.json')
    need(owner['finished'] is True and owner['complete'] is False and natural(owner['preparation_job']) and
        natural(owner['seal_job']) and case['finished'] is True and case['complete'] is False and
        case['native_launch_consumed'] is False and case.get('capacity_ticket') is None and
        'main_resource_limit:maximum_wall_seconds' in case['error'],'actual_closed522_guard_refusal')
    closed=read(C/'p8-evaluation522-native-job-01/result.json');identity=read(C/'p8-evaluation522-native-job-01/owned-process.json')
    need(closed==owner['native_job']==read(OLD/'whole-worker-job.json') and closed['execution']=='process_error' and
        closed['returncode']==1 and closed['validity']=='valid' and closed['all_processes_closed'] is True and
        closed['descendants_terminated'] is False and identity['pid']==772 and identity['creation_filetime']==
        closed['process_times']['creation_filetime']=='134414025929660275' and
        closed['process_times']['exit_filetime']=='134414027244949993' and identity['job_name']==closed['job_name']==
        'Local\\AxoneWorker-f0b6e82a-58ca-4d5c-bed2-e9cf49012e8a','exact_closed522_case_actor')
    need(not (OLD/'native-gate').exists() and not CLAIM.parent.exists(),'522_never_started_Native_and_same_first_claim_absent')
    source=read(OLD/'execution-source.json');need(source['root_commit']=='3e94b4e6f63b53f3fe71db4375005401aca20ca3' and
        source==read(C/'p8-evaluation522-source-01/source.json'),'actual522_execution_source')
    need((OLD/'execution-protocol.json').read_bytes()==(C/'p8-evaluation522-source-01/protocol.json').read_bytes(),
        'actual_closed522_protocol')
    for row in source['files']:need(record(OLD/('execution-'+row['name']))=={k:row[k] for k in ('bytes','sha256')},'actual_immutable522_entry')
    pointer=D/'Seals/p8-evaluation522-span25-r01-seq-01/pointer.archive.json'
    need(owner['pointer']==ref(pointer),'sealed522_negative_pointer')
    with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(SimpleNamespace(data_root=D,archive_id=limits['archive_id'],
        maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'],verify_pointer=pointer))
    return dict(complete=True,case_result=ref(OLD/'result.json'),controller=ref(OLD_OWNER/'result.json'),closed_case=ref(C/'p8-evaluation522-native-job-01/result.json'),
        pointer=ref(pointer),Native522_started=False,allocation522_created=False,physical_execution_sha256=PHYSICAL)


def ready(p,parent,context,*,require_absent_claim=True):
    _,_,current,runtime,policy,retained,binding,lifecycle,limits,request=context
    boundary=closed_zero522(lifecycle,limits) if require_absent_claim else None
    preparation=read(OLD_PREPARE/'verification.json');closed=read(OLD_PREPARE/'result.json')
    need(natural(closed) and closed['process_times']['creation_filetime']=='134414012037515749' and
        closed['process_times']['exit_filetime']=='134414025929328625' and preparation['complete'] is True and
        preparation['Native_started'] is preparation['models_executed'] is preparation['reservations_created'] is False,
        'successful_original522_preparation_no_regeneration')
    condition,provenance,original_data,physical,manifest=parent.frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request)
    need(record(parent.READING/'verification.json')==p['accepted_Cal511_proof'] and physical==preparation['physical_execution_sha256']==PHYSICAL and
        preparation['parent']==provenance and preparation['data_inputs'][:4]==original_data and
        preparation['expected_windows']==266 and preparation['expected_fresh_imports']==2,'same_accepted_Cal_and_complete_old_preparation')
    retention=read(RETAINED/'retention.json');packet=RETAINED/'evaluation-phase-packet.jsonl'
    need(retention['packet_regenerated'] is False and retention['physical_execution_sha256']==PHYSICAL and
        retention['original_packet']==preparation['packet'] and record(packet)==p['retained_packet'] and
        retention['retained_packet']==ref(packet),'exact_retained522_packet_not_regenerated')
    data=copy.deepcopy(preparation['data_inputs']);need(len(data)==5 and data[-1]['name']=='P8_evaluation_phase_packet' and
        {k:data[-1][k] for k in ('path','bytes','sha256')}==preparation['packet'],'original_five_input_roster')
    data[-1]=dict(name='P8_evaluation_phase_packet',**ref(packet))
    for row in data:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'immutable_actual525_input')
    return boundary,preparation,provenance,data,manifest


def preparation_worker(p,parent,context):
    state=dict(complete=False,models_executed=False,Native_started=False,reservations_created=False,Train_executed=False,Cal_executed=False,packet_regenerated=False)
    try:
        boundary,preparation,provenance,data,manifest=ready(p,parent,context)
        state.update(complete=True,closed522_zeroNative=boundary,accepted_parent=provenance,data_inputs=data,
            original522_preparation=ref(OLD_PREPARE/'verification.json'),physical_execution_sha256=PHYSICAL,runtime_fingerprint=manifest['runtime_fingerprint'])
    except Exception:state['error']=traceback.format_exc()
    save(Path.cwd()/'verification.json',state);return 0 if state['complete'] else 1


def case_worker(own,p,parent,context,guard):
    _,_,current,runtime,policy,retained,binding,lifecycle,old,request=context
    limits=dict(old);limits.update(native_limits=p['native_limits'],primary_limits=p['primary_limits'],reserved_bytes=p['reserved_bytes'],
        maximum_archive_bytes=p['maximum_archive_bytes'],maximum_archive_files=p['maximum_archive_files'])
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_server15_native_gate',schema_version=1,execution_scope='P8_retained_frozen_Evaluation',
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,Train_executed=False,Cal_executed=False,
        packet_regenerated=False,independent_Evaluation_reading_complete=False,classification_attested=False,full_P8_accepted=False)
    slot=monitor=None
    try:
        boundary,preparation,provenance,data,manifest=ready(p,parent,context)
        save(OUT/'closed522-zeroNative.json',boundary);save(OUT/'accepted-parent.json',provenance)
        lifecycle.OUT=OUT;lifecycle.CLAIM=CLAIM
        slot=lifecycle.host_slot(limits,time.monotonic()+limits['maximum_host_wait_seconds']);ready(p,parent,context)
        monitor=guard.make_guard(OUT,p,manifest);save(OUT/'resource-preflight.json',monitor.preflight())
        save(OUT/'guard-adapter.json',dict(qualified524=ref(GUARD/'verification.json'),actual_legacy_base=own['actual_legacy_guard_base'],
            wall_ownership=monitor.wall_ownership,SDK_modified=False))
        pool=lifecycle.DiskCapacity(limits['capacity_registry'])
        ticket=pool.reserve(ATTEMPT,CASE,limits['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex);state['capacity_ticket']=ref(ticket)
        admitted=pool.admit(ticket,case_id=CASE,root_commit=limits['compiled_base_root'],storage_id=limits['archive_id'],minimum_bytes=p['reserved_bytes'])
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(runtime.OUT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=159600,asan_options='',cooperative_runtime_capture=True,
            process_limits={k:p['native_limits'][k] for k in ('memory_bytes','maximum_processes')},worker_lock=str(D/'Locks/native-worker.lock'),
            artifact_directories={},data_inputs=data)
        need(lifecycle.supported_specification(spec),'supported_frozen_data_gate');lifecycle._filter_argument(spec);save(OUT/'gate-specification.json',spec)
        claim=dict(kind='axone_P8_post_Cal_Evaluation_first_physical_claim',schema_version=1,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,producer_root=own['root_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
            accepted_parent=provenance,closed_zeroNative522=boundary,data_inputs=data,capacity_admission=admitted,
            guard524=ref(GUARD/'verification.json'),packet_regenerated=False,Train_allowed=False,Cal_allowed=False,
            automatic_native_retry_allowed=False,classification_attested=False,full_P8_accepted=False)
        CLAIM.parent.mkdir(parents=True,exist_ok=False);lifecycle.persist_claim(claim);lifecycle.copy_new(CLAIM,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=ref(CLAIM),physical_execution_sha256=PHYSICAL)
        gate=lifecycle.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_Native_closure')
        ready(p,parent,context,require_absent_claim=False);need(record(CLAIM)==record(OUT/'first-native-claim.json'),'immutable_same_physical_claim')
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


def seal_worker(lifecycle,limits):
    closed=read(OWNER/'native-job.json');need(closed['all_processes_closed'],'actual_case_worker_closed')
    save(OUT/'whole-worker-job.json',closed);lifecycle.copy_new(OWN/'source.json',OUT/'execution-source.json');lifecycle.copy_new(OWN/'protocol.json',OUT/'execution-protocol.json')
    for row in read(OWN/'source.json')['files']:lifecycle.copy_new(OWN/row['name'],OUT/('execution-'+row['name']))
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
    args=dict(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        lifecycle.archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT));lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=ref(pointer),independent_scientific_reading_complete=False));return 0


def main():
    own,p,parent,context,guard=declaration();lifecycle=context[7];limits=dict(context[8])
    limits.update(maximum_archive_bytes=p['maximum_archive_bytes'],maximum_archive_files=p['maximum_archive_files'])
    if sys.argv[1:]==['--prepare-worker']:return preparation_worker(p,parent,context)
    if sys.argv[1:]==['--case-worker']:return case_worker(own,p,parent,context,guard)
    if sys.argv[1:]==['--seal']:return seal_worker(lifecycle,limits)
    need(not sys.argv[1:] and not OWNER.exists(),'first_actual_frozen_Evaluation_controller');OWNER.mkdir()
    state=dict(complete=False,finished=False,Train_executed=False,Cal_executed=False,packet_regenerated=False,independent_Evaluation_reading_complete=False,full_P8_accepted=False)
    api=load('P8_evaluation525_bounded_query',OWN/'bounded_windows_job_membership.py')
    def run(arguments,output,memory_bytes,processes,seconds):
        observations=[]
        with lifecycle.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
            memory_bytes=memory_bytes,maximum_processes=processes,maximum_wall_seconds=seconds) as job:
            api.install(job,observations);closed=job.wait()
        save(output/'bounded-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False));return closed
    try:
        prepared=run(['--prepare-worker'],PREPARE,2*GIB,16,1800);state['preparation_job']=prepared
        need(natural(prepared) and read(PREPARE/'verification.json')['complete'] is True,'preparation_failed_no_Native_or_reservation')
        closed=run(['--case-worker'],JOB,p['outer_limits']['memory_bytes'],p['outer_limits']['maximum_processes'],p['outer_limits']['maximum_wall_seconds'])
        state['native_job']=closed;save(OWNER/'native-job.json',closed);need(closed['all_processes_closed'],'case_job_still_open')
        result=read(OUT/'result.json');state['native_checks_passed']=result.get('native_checks_passed',False)
        sealed=run(['--seal'],C/'p8-evaluation525-seal-01',2*GIB,16,1800);state['seal_job']=sealed;need(natural(sealed),'seal_failed_Evaluation_preserved')
        seal=read(C/'p8-evaluation525-seal-01/verification.json');state['pointer']=seal['pointer']
        if result.get('capacity_ticket') is not None:
            ticket=lifecycle.bound(result['capacity_ticket']);pointer=lifecycle.bound(seal['pointer'])
            state['capacity_settlement']=lifecycle.DiskCapacity(limits['capacity_registry']).commit_closed(ticket['token'],pointer['total_bytes'],pointer);state['quantity_settled']=True
        need(natural(closed) and result['complete'] and result.get('native_checks_passed',False),'Evaluation_failed_no_automatic_replay')
        state.update(complete=True,acquisition_and_sealing_complete=True,independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
