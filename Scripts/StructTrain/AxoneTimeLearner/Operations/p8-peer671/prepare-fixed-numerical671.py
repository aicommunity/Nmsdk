"""Bind exact original525 inputs and accepted526 baseline to fixed-header control670."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer671-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('prepare671_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_fixed_header671_numerical_admission' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['first_claim_consumption_allowed'] is False and P['reserved_bytes']==GIB and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite671_metadata_admission')
ctx=support.PeerControl(671,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-fixed-header671-numerical-admission-01'
ARTIFACT=D/'Reviews/p8-fixed-control670-runtime-admission-01'
FP='19fa69a30096b99af663f8c686b3c3a08418d44a0cf294468e25bc784c35d1f0'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
CASE='p8num_span25_r01_matrix7_fixed_header';ATTEMPT='p8-fixed-numeric672-n15-span25-r01-01'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/fixed-header-numerical-control-v1/n15-span25-r01-inputs.json'
SDK_ROOT='686dbaf1267f2844f9eab939038617f0e9f7ae5c'


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,first_claim_consumed=False,
               numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,reservations_created=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('verification.json','owner.json','runtime.json'):
            path=(C/'p8-peer670-aqua3060-01'/name) if name!='runtime.json' else ARTIFACT/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission670/'+name),'exact670_'+name)
        proof=support.read(C/'p8-peer670-aqua3060-01/verification.json')
        support.need(proof['complete'] is True and proof['source_files']==648 and proof['linked_objects']==97 and
            support.natural(support.read(C/'p8-peer670-aqua3060-01/owner.json')),'independently_closed670')
        previous=C/'p8-numeric536-source-01/prepare-peer-control536.py'
        support.need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-numeric536/prepare-peer-control536.py'),'qualified_original_input_and_baseline_reader')
        old=support.load('prepare671_original536',previous);data=old.original_inputs();baseline=old.baseline()
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=support.read(ARTIFACT/'runtime.json');verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'] and
            manifest['source_closure']['root']['head']==SDK_ROOT,'exact_fixed_header_runtime_and_SDK')
        support.need(support.record(D/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_archive')
        physical=dict(kind='axone_fixed_header_M4_first_target_numerical_control',schema_version=1,execution_node='AQUA3060',
            native_ID=ID,phase='IndependentTest',ordinal=0,M=4,frequency_hz=20000,samples=30001,
            executable_sha256=manifest['executable']['sha256'],INI_sha256=manifest['app_ini']['sha256'],
            library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
            input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in data])
        key=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        claim=D/'PrimaryClaims/P8FixedHeaderNumericalControl'/key/'first-native-claim.json'
        support.need(not claim.parent.exists(),'new_fixed_runtime_control_unconsumed')
        config=dict(kind='axone_P8_fixed_header_numerical_control_inputs',schema_version=1,case_id=CASE,attempt_id=ATTEMPT,
            execution_node='AQUA3060',purpose='fixed_header_first_target_numerical_control',
            original_inputs=data,baseline=baseline,control_artifact=support.ref(C/'p8-peer670-aqua3060-01/verification.json'),
            control_runtime_manifest=support.ref(ARTIFACT/'runtime.json'),runtime_fingerprint=FP,source_root=str(SDK),source_commit=SDK_ROOT,
            native_ID=ID,physical_definition=physical,physical_execution_sha256=key,first_claim=str(claim),
            expected_windows=1,expected_samples=30001,expected_dense_scalars=450015,
            native_limits=dict(memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600),
            outer_limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400),reserved_bytes=GIB,
            maximum_primary_bytes=512*MIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,
            original_Train_or_Cal_reexecution=False,threshold_selection=False,whole_scientific_Test_replay=False,
            automatic_native_retry_allowed=False,numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
        support.save(OUT/'numeric-control-inputs.json',config)
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        support.need(pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and pool.capability['disk_root']==str(D),'original_central_registry')
        ticket=pool.reserve(ATTEMPT,CASE,SDK_ROOT,GIB,uuid.uuid4().hex);value.update(reservations_created=True,capacity_ticket=support.ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=SDK_ROOT,storage_id=pool.capability['storage_id'],minimum_bytes=GIB)
        support.save(OUT/'admission.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            configuration=support.ref(OUT/'numeric-control-inputs.json'),case_id=CASE,attempt_id=ATTEMPT,
            physical_execution_sha256=key,capacity_admission=admitted,first_claim=str(claim),first_claim_consumed=False,
            Native_allowed_only_after_config_Git_publication=True,automatic_native_retry_allowed=False,
            numerical_equivalence_attested=False,scientific_dispatch_admitted=False))
        support.need(old.original_inputs()==data and old.baseline()==baseline and not claim.parent.exists(),'unchanged_originals_and_unconsumed_claim')
        verify_runtime(manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],physical_execution_sha256=key,
            generated_config_workspace_path=CONFIG,generated_configuration=support.ref(OUT/'numeric-control-inputs.json'),
            admission=support.ref(OUT/'admission.json'),quantity_reserved_bytes=GIB)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())