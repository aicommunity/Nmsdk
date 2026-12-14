"""Exercise real ticket/runtime/current-owner checks, stop before claim/Native."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer689-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity689_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_real_preclaim_qualification' and P['Native_allowed'] is
    P['first_claim_consumption_allowed'] is False and P['fixture_reserved_bytes']==8*1024**3,
    'explicit_preclaim_only_fixture')
ctx=support.PeerControl(689,Path(__file__),P,source_files=10)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    result=dict(complete=False,Native_executed=False,permanent_claim_created=False,
                scientific_conditions_executed=0,new_scientific_reservations_created=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_case_execution as execution
        import p8_activity_semantics as science
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        queue=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'operations-v1/activity20-queue-v1.json'))
        row=next(r for r in queue['cases'] if r['span_ms']==25 and r['initial']=='uniform' and r['method']=='activity_plastic')
        source_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],row['source']['workspace_path'])
        source=science.validate_source(row,source_raw)
        support.need(support.record(D/'archive.root.json')==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4') and
            shutil.disk_usage(D).free>=72*1024**3,'identified_disk_with_headroom')
        old=DiskCapacity(support.C/'bound-runtime-control-primary-capacity-v1')
        pool=DiskCapacity.create(support.C/'p8-activity689-fixture-capacity-v1',D,
            old.capability['storage_id'],old.capability['volume_serial'],8*1024**3)
        attempt=ctx.out.name
        ticket=pool.reserve(attempt,row['case_id'],support.SDK_ROOT,8*1024**3,uuid.uuid4().hex,purpose='native')
        result['fixture_reservation_created']=True
        central=pool.admit(ticket,case_id=row['case_id'],root_commit=support.SDK_ROOT,
            storage_id=pool.capability['storage_id'],minimum_bytes=8*1024**3)
        key=hashlib.sha256(b'qualification689-no-model-no-claim\0'+source_raw).hexdigest()
        claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
        actual=copy.deepcopy(source)
        actual.update(runtime_execution_allowed=True,independent_Test_available_to_training=False,
            native_case_id=row['case_id'],native_attempt_id=attempt,planned_physical_execution_sha256=key,
            repaired_runtime_fingerprint=execution.FP,actual_resource_ticket=central)
        raw=(json.dumps(actual,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
        receiver=source['training_binding']['physical_and_algorithm_parameters']['receiver_reference']
        receiver_ref=support.ref(D/receiver['archive_relative'])
        support.need(receiver_ref['sha256']==receiver['archive_sha256'],'exact_accepted_receiver')
        admission=dict(complete=True,execution_node=ctx.node,case_id=row['case_id'],attempt_id=attempt,
            physical_execution_sha256=key,runtime_case=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
            scientific_runtime_fingerprint=execution.FP,native_ID=execution.ID,native_limits=execution.NATIVE,
            outer_limits=execution.OWNER,first_claim_consumed=False,independent_Test_admitted=False,
            automatic_retry_allowed=False,central_capacity_admission=central,
            capacity_ticket=support.ref(ticket),first_claim=str(claim))
        support.save(ctx.out/'fixture-admission.json',dict(admission=admission,not_scientific_authority=True))
        manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json')
        import p8_longwall_output_guard as file_guard
        import p8_server15_cohost_resources as memory
        monitor=memory.MemoryGuard(file_guard.make_guard(ctx.out,P,manifest))
        code=execution.execute(ctx,support,row=row,source_raw=source_raw,configuration_raw=raw,
            admission=admission,pool=pool,runtime_manifest=manifest,receiver_reference=receiver_ref,
            monitor=monitor,qualification_only=True)
        observed=support.read(ctx.out/'result.json')
        support.need(code==0 and observed['complete'] is observed['actual_preclaim_controlplane_qualified'] is True and
            observed['Native_executed'] is observed['first_claim_consumed'] is False and
            not claim.parent.exists() and not (ctx.out/'native-gate').exists(),'real_preclaim_path_without_native')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_preclaim_controlplane_qualified=True,activity_executor_source_record=support.record(OWN/'p8_activity_case_execution.py'),
            actual_current_owner=observed['original_coordinator'],fixture_ticket=support.ref(ticket),
            fixture_reservation_retained_without_automatic_release=True,
            production_owner_limit_check_still_required=execution.OWNER,native_gate_execution_qualified=False,
            automatic_scientific_dispatch_admitted=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
