"""Reserve .15E quantity and freeze one cross-host M4 numerical control.

No Native, models, claims consumed, training, calibration or Test replay.
The original five inputs and accepted baseline are retained unchanged.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-peer583-source-01'
OUT=D/'Reviews/p8-minipc-numeric583-admission-01'
JOB=C/'p8-peer583-job-01'
ARTIFACT=D/'Reviews/p8-peer-control535-artifact-01'
PREFIX=D/'Reviews/p8-Evaluation526-window0-01'
SOURCE535='b3459272dda9e8a84c5e2bd6d03b95413e4c5069'
CONTROL_FP='cb47f8bd8284d0caa4bdee910d8376e772e2faf8ed5ce9516aad489bd052c439'
SDK_ROOT='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
CASE='p8num_span25_r01_matrix7_n8'
ATTEMPT='p8-peer-numeric584-n8-span25-r01-01'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
CONFIG_PATH='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/platform-numerical-control-v1/n8-span25-r01-inputs.json'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_minipc_numeric583_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_minipc_numeric583_'+reason)


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def save(path,value):
    raw=encoded(value);need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer583_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_minipc_numerical583_admission',schema_version=1,node='AQUA3060',execution_node='MINIPC',
        case_id=CASE,attempt_id=ATTEMPT,expected_ID=ID,control_runtime_fingerprint=CONTROL_FP,
        control_artifact_root=SOURCE535,SDK_root=SDK_ROOT,expected_windows=1,expected_samples=30001,expected_scalars=450015,
        exact_original_inputs=5,generated_config_workspace_path=CONFIG_PATH,reserved_bytes=GIB,
        claim_namespace='P8PeerNumericalControl',Native_allowed=False,models_allowed=False,compiler_allowed=False,
        first_native_claim_consumption_allowed=False,automatic_native_retry_allowed=False,
        numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
        native_limits=dict(memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600),
        outer_limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400),
        maximum_peer_primary_bytes=512*MIB,maximum_peer_log_bytes=64*MIB,minimum_peer_free_bytes=32*GIB,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def original_inputs():
    case=D/'NativeChecks/p8-evaluation525-span25-r01-seq-01'
    spec=read(case/'gate-specification.json');claim=read(case/'first-native-claim.json');data=spec['data_inputs']
    expected=[('P8_export_manifest',1706,'b009f0639a04008e070f2d9bb9278226d39bbeb7492b09c53548412f3e5d7076'),
        ('P8_external_freeze',1075,'81eb08b435a83c56c14896535ebf476296932f1300880704c3e50681d9b13d58'),
        ('P8_frozen_archive',85307,'8df2204ccf417d667f5b66dee83b38274ebdb0a2a12b8eb5459cde608c1e4ea7'),
        ('P8_calibration_report',23089,'14e7f207a34374e47afd08328899bb9d6ad8e26b6dfd06a54ad7bd6014b6a0e9'),
        ('P8_evaluation_phase_packet',54667,'ed112da427236903e8f41687198d956dcc1114c31e8c12ff72bb4233f8ae3a56')]
    need(data==claim['data_inputs'] and len(data)==5 and claim['physical_execution_sha256']==
        '28c5320d1985897af36eae71b76fc38a7233c3627b118cb6ea34f0d00abf6d20','original_actual525_roster')
    for row,(name,size,sha) in zip(data,expected):
        need(row['name']==name and row['bytes']==size and row['sha256']==sha and
            record(row['path'])==dict(bytes=size,sha256=sha) and Path(row['path']).resolve().is_relative_to(D.resolve()),'exact_original_frozen_input')
    return data


def baseline():
    need(record(PREFIX/'verification.json')==dict(bytes=735,sha256='2e79068f86c98c84aa4ec08ffc75ab06c8913ad2128f47e225acc5ac442cb8b1') and
        read(PREFIX/'verification.json')['complete'] is True and natural(read(PREFIX/'owner.json')),'accepted526_complete_baseline')
    need(record(PREFIX/'actual-window-reading.json')==dict(bytes=4256,sha256='aecb2c0138ad47057c48342be97eb21295e5eea748cd4340fc801cfe45a1ff24'),
        'exact526_reading')
    value=read(PREFIX/'actual-window-reading.json');window=value['closed_window']
    need(value['complete'] is True and value['reading']['samples']==30001 and value['reading']['scalars']==450015 and
        record(window['path'])=={k:window[k] for k in ('bytes','sha256')} and
        Path(window['path'])==D/'NativeChecks/p8-evaluation525-span25-r01-seq-01/native-gate/native/P8ScientificEvaluation/IndependentTest_0.json.zlib',
        'actual_retained_first_window_not_recomputed')
    return dict(accepted_reading=ref(PREFIX/'actual-window-reading.json'),accepted_proof=ref(PREFIX/'verification.json'),
        window=window,store=str(Path(window['path']).parent.parent/'P8ScientificEvaluationStore'))


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        reservations_created=False,first_native_claim_consumed=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        need(record(D/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),
            'identified_actual15E')
        need(record(ARTIFACT/'verification.json')==dict(bytes=1258,sha256='60571dc27ef6525392f2ce251f467b200676d9c2827bc6513c9f8acae5758220'),
            'exact535_artifact_admission')
        proof=read(ARTIFACT/'verification.json');owner=read(ARTIFACT/'owner.json')
        need(proof['complete'] is True and proof['producer_root']==SOURCE535 and proof['objects']==97 and proof['retained_objects']==96 and
            proof['sources']==648 and natural(owner) and owner==read(C/'p8-artifact535-job-01/result.json') and
            owner['process_times']['creation_filetime']=='134414127668675025' and owner['process_times']['exit_filetime']=='134414129296049005',
            'actual_natural_closed535')
        manifest_path=ARTIFACT/'runtime.json';need(record(manifest_path)==dict(bytes=17444,
            sha256='127b62e6a91a8bc9c3927fe700fde23c1d2a4b15c11087df4798a6d397fd104b'),'actual535_manifest_bytes')
        manifest=read(manifest_path);verify_runtime(manifest)
        need(manifest['runtime_fingerprint']==CONTROL_FP and source_closure(SDK)==manifest['source_closure'] and
            manifest['build_flags']['numerical_control_ID']==ID,'same_control_code_and_clean_SDK')
        data=original_inputs();saved_baseline=baseline()
        physical=dict(kind='axone_peer_M4_first_target_numerical_control',schema_version=1,execution_node='MINIPC',
            native_ID=ID,phase='IndependentTest',ordinal=0,M=4,frequency_hz=20000,samples=30001,
            executable_sha256=manifest['executable']['sha256'],INI_sha256=manifest['app_ini']['sha256'],
            library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
            input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in data])
        key=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        claim=D/'PrimaryClaims/P8PeerNumericalControl'/key/'first-native-claim.json'
        need(not claim.parent.exists(),'first_diagnostic_identity_not_previously_consumed')
        config=dict(kind='axone_P8_peer_numerical_control_inputs',schema_version=1,case_id=CASE,attempt_id=ATTEMPT,
            execution_node='MINIPC',purpose='cross_machine_first_target_numerical_control',
            original_Train_or_Cal_reexecution=False,whole_scientific_Test_replay=False,threshold_selection=False,
            original_inputs=data,baseline=saved_baseline,control_artifact=ref(ARTIFACT/'verification.json'),
            control_runtime_manifest=ref(manifest_path),runtime_fingerprint=CONTROL_FP,
            source_root=str(SDK),source_commit=SDK_ROOT,native_ID=ID,physical_definition=physical,physical_execution_sha256=key,
            first_claim=str(claim),expected_windows=1,expected_samples=30001,expected_dense_scalars=450015,
            native_limits=p['native_limits'],outer_limits=p['outer_limits'],reserved_bytes=GIB,
            maximum_peer_primary_bytes=p['maximum_peer_primary_bytes'],maximum_peer_log_bytes=p['maximum_peer_log_bytes'],
            minimum_peer_free_bytes=p['minimum_peer_free_bytes'],automatic_native_retry_allowed=False,
            numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
        save(OUT/'numeric-control-inputs.json',config)
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        need(pool.capability['storage_id']==ARCHIVE and pool.capability['disk_root']==str(D),'actual_central_quantity_registry')
        ticket=pool.reserve(ATTEMPT,CASE,SDK_ROOT,GIB,uuid.uuid4().hex);state.update(reservations_created=True,capacity_ticket=ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=SDK_ROOT,storage_id=ARCHIVE,minimum_bytes=GIB)
        save(OUT/'admission.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            case_id=CASE,attempt_id=ATTEMPT,configuration=ref(OUT/'numeric-control-inputs.json'),
            physical_execution_sha256=key,capacity_admission=admitted,first_claim=str(claim),first_claim_consumed=False,
            peer_preflight_and_own_host_model_lock_still_required=True,compiler_allowed=False,Train_allowed=False,Cal_allowed=False,
            whole_Test_replay_allowed=False,only_declared_single_window_control_allowed=True,
            numerical_equivalence_attested=False,scientific_dispatch_admitted=False))
        need(original_inputs()==data and baseline()==saved_baseline and not claim.parent.exists(),'unchanged_originals_and_unconsumed_claim')
        verify_runtime(manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            generated_config_workspace_path=CONFIG_PATH,generated_configuration=ref(OUT/'numeric-control-inputs.json'),
            admission=ref(OUT/'admission.json'),physical_execution_sha256=key,quantity_reserved_bytes=GIB,
            only_control_peer_launch_after_Git_publication=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_one_control_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_minipc_numeric583_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
