"""Two engineering attachment-only bodies; never repeat scientific652 claims."""
import importlib.util
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer660-source-01')
spec=importlib.util.spec_from_file_location('diagnostic660_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
GIB,MIB=1024**3,1024**2
ID='AxoneP8ScientificTrainCal.DiagnosesManagedControllerAttachmentWithoutCalculations'
FP='5c323109079feac891479daecfe31b2270fdc6c87512d0e073d65ef7c7dcad18'
support.need(P['kind']=='axone_P8_dependency660_engineering_execution' and P['node']=='AQUA3060' and
    P['engineering_native_ID']==ID and P['Native_allowed'] is True and
    P['scientific_TrainCal_allowed'] is P['new_scientific_claims_allowed'] is P['automatic_retry_allowed'] is False and
    P['maximum_engineering_primary_bytes']==256*MIB and
    P['limits']==dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=1800),'finite660_engineering_only')
ctx=support.PeerControl(660,Path(__file__),P,source_files=5)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
RUNTIME=D/'Reviews/p8-dependency659-runtime-admission-01/runtime.json'
OUT=D/'Reviews/p8-dependency660-engineering-01'


def worker():
    state=dict(complete=False,Native_executed=False,scientific_TrainCal_executed=False,
               new_scientific_claim_created=False,scientific_runtime_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        accepted=support.C/'p8-peer659-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((accepted/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission659/'+name),'exact_closed656_Git_receipt')
        proof=support.read(accepted/'verification.json')
        support.need(proof['complete'] is True and support.natural(support.read(accepted/'owner.json')) and
            support.record(RUNTIME)=={k:proof['runtime_manifest'][k] for k in ('bytes','sha256')},'actual_qualified656_runtime')
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        manifest=support.read(RUNTIME);verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],
                     'exact_engineering_runtime_and_unchanged_execution_SDK')
        resources=support.load('diagnostic660_actual_resources',OWN/'p8_local_cohort_dispatch.py').resources
        support.need(resources()['available_physical_bytes']>=16*GIB and shutil.disk_usage(D).free>=265*GIB,
                     'RAM_and_all_old_disk_grants_headroom')
        results=[]
        for label in ('seq','roundrobin'):
            case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label
            admission=support.read(support.C/'p8-peer647-aqua3060-01'/case/'admission.json')
            claim=Path(admission['first_claim']);claim_before=support.record(claim)
            directory=OUT/label;directory.mkdir(exist_ok=False);inputs=directory/'inputs';inputs.mkdir(exist_ok=False)
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],admission['generated_config_workspace_path'])
            support.need(len(raw)==admission['runtime_case']['bytes'] and
                         __import__('hashlib').sha256(raw).hexdigest()==admission['runtime_case']['sha256'],
                         'unchanged_original647_actual_configuration')
            config=inputs/'runtime-case.json';config.write_bytes(raw)
            receiver=inputs/'receiver-reference.json';shutil.copyfile(admission['receiver_reference']['path'],receiver)
            support.need(support.record(receiver)=={k:admission['receiver_reference'][k] for k in ('bytes','sha256')},
                         'unchanged_original_receiver_archive')
            limits=dict(maximum_wall_seconds=600,maximum_memory_bytes=6*GIB,maximum_primary_bytes=128*MIB,
                        maximum_log_bytes=16*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
            guard=OutputBudgetGuard(directory,directory/'resource-cancel.json',limits)
            support.save(directory/'preflight.json',dict(output=guard.preflight(),memory=resources(),
                existing_scientific_claim=support.ref(claim),scientific_claim_may_be_modified=False))
            def monitor(sample):
                before=guard.samples;guard(sample)
                if guard.samples!=before and guard.first_stop is None:
                    memory=resources()
                    if memory['available_physical_bytes']<2*GIB:
                        guard._stop('minimum_available_physical_memory',memory,sample)
            specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(RUNTIME),
                source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=600,asan_options='',
                cooperative_runtime_capture=True,process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),
                worker_lock=str(directory/'native-worker.lock'),artifact_directories={},data_inputs=[
                    dict(name='P8_private_train_cal_case',**support.ref(config)),
                    dict(name='P8_receiver_reference',**support.ref(receiver))])
            support.need(supported_specification(specification),'supported_engineering_only_specification')
            support.save(directory/'gate-specification.json',specification)
            gate=run_native_gate(directory/'gate-specification.json',directory/'native-gate',
                                 monitor=monitor,cancel_file=guard.cancel)
            state['Native_executed']=True
            closed=support.read(directory/'native-gate/process/result.json')
            support.need(closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
                gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed') and
                audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],
                'actual_closed_diagnostic_including_attachment_failure')
            report=directory/'native-gate/native/P8AttachmentDiagnostic/attachment-report.json'
            dependencies=directory/'native-gate/native/P8AttachmentDiagnostic/dependencies-before-attachment.json'
            support.need(report.is_file() and dependencies.is_file() and support.record(claim)==claim_before,
                         'native_dependency_report_and_unchanged_scientific_claim')
            result=dict(label=label,case_id=case,gate=gate,closed=closed,attachment_report=support.ref(report),
                        attachment=support.read(report),dependency_report=support.ref(dependencies),
                        native_dependencies=support.read(dependencies),resource_report=guard.report(),
                        scientific_claim_unchanged=True,scientific_training_performed=False)
            support.save(directory/'diagnostic-result.json',result);results.append(result)
        verify_runtime(manifest)
        support.need(source_closure(SDK)==manifest['source_closure'] and
            sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<256*MIB,'unchanged_SDK_and_finite_engineering_primary')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],diagnostics=results,
                     runtime_fingerprint=FP,diagnostic_cases_closed=2)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    if OUT.is_dir():support.save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
