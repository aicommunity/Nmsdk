"""One engineering cold-construction body for roster1/2/4/8/16; zero calculations."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer666-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('roster666_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
ID='AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations'
FP='798bac08bab89d2151e9b133c41da672a5312fcac00e1e0dc9433785f7dc7637'
support.need(P['kind']=='axone_P8_native_rewire666_roster_regression' and P['node']=='AQUA3060' and
    P['expected_rosters']==[1,2,4,8,16] and P['Native_allowed'] is True and
    P['physical_calculations_allowed'] is P['scientific_TrainCal_allowed'] is P['automatic_retry_allowed'] is False and
    P['limits']==dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=1200),'finite666_cold_rosters_only')
ctx=support.PeerControl(666,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-native-rewire666-construction-01'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RUNTIME=D/'Reviews/p8-dependency664-runtime-admission-01/runtime.json'


def worker():
    value=dict(complete=False,Native_executed=False,physical_calculations=0,scientific_TrainCal_executed=False,
               new_scientific_claim_created=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer664-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission664/'+name),'actual_closed664')
        accepted=support.read(C/'p8-peer664-aqua3060-01/verification.json')
        support.need(accepted['complete'] is True and support.natural(support.read(C/'p8-peer664-aqua3060-01/owner.json')) and
            support.record(RUNTIME)=={k:accepted['runtime_manifest'][k] for k in ('bytes','sha256')},'qualified664_runtime')
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        manifest=support.read(RUNTIME);verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],'unchanged_engineering_runtime')
        resources=support.load('roster666_resources',OWN/'p8_local_cohort_dispatch.py').resources
        support.need(resources()['available_physical_bytes']>=16*GIB and shutil.disk_usage(D).free>=265*GIB,'actual_Ram_and_old_grants_headroom')
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'actual-engineering-build-v1/native-rewire666-rosters.json')
        packet=json.loads(raw);authority=packet['authority'];original=authority['source_recipe']
        source=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],original['workspace_path'])
        support.need(len(source)==original['bytes'] and __import__('hashlib').sha256(source).hexdigest()==original['sha256'] and
            packet['cases']==json.loads(source)['cases'] and [r['receiver_count'] for r in packet['cases']]==[1,2,4,8,16] and
            packet['runtime_execution_allowed'] is True and packet['model_calculations_allowed'] is False and
            authority['runtime_fingerprint']==FP and authority['training_allowed'] is False,'exact_original_five_recipes_and_outer_engineering_grant')
        config=OUT/'runtime-recipes.json';config.write_bytes(raw)
        references=[r['physical_and_algorithm_parameters']['receiver_reference'] for r in packet['cases']]
        support.need(all(r==references[0] for r in references),'same_P5_reference_for_all_rosters')
        relative=Path(references[0]['archive_relative']);support.need(not relative.is_absolute() and '..' not in relative.parts,'owned_archive_relative_path')
        receiver=D/relative;support.need(support.record(receiver)['sha256']==references[0]['archive_sha256'],'original_receiver_archive')
        protected={}
        for label in ('seq','roundrobin'):
            admission=support.read(C/'p8-peer647-aqua3060-01'/('p8s_span25_r02_cyclic_o0_uniform_managed_'+label)/'admission.json')
            protected[admission['first_claim']]=support.record(admission['first_claim'])
        guard=OutputBudgetGuard(OUT,OUT/'resource-cancel.json',dict(maximum_wall_seconds=600,maximum_memory_bytes=6*GIB,
            maximum_primary_bytes=128*MIB,maximum_log_bytes=16*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.))
        support.save(OUT/'preflight.json',dict(output=guard.preflight(),memory=resources(),old_scientific_claims=protected))
        def monitor(sample):
            before=guard.samples;guard(sample)
            if before!=guard.samples and guard.first_stop is None:
                memory=resources()
                if memory['available_physical_bytes']<2*GIB:guard._stop('minimum_available_physical_memory',memory,sample)
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(RUNTIME),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=600,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=str(OUT/'native-worker.lock'),artifact_directories={},
            data_inputs=[dict(name='P8_private_build_cases',**support.ref(config)),dict(name='P8_receiver_reference',**support.ref(receiver))])
        support.need(supported_specification(specification),'supported_cold_construction_only_gate')
        support.save(OUT/'gate-specification.json',specification)
        gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=guard.cancel)
        value['Native_executed']=True;closed=support.read(OUT/'native-gate/process/result.json')
        support.need(closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and gate['validity']=='valid' and
            audit_junit(OUT/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'actual_closed_roster_body')
        support.need(all(support.record(path)==record for path,record in protected.items()),'original_scientific_claims_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],gate=gate,closed=closed,resource_report=guard.report(),
                     construction_checks_passed=gate['assertion_status']=='passed',scientific_claims_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
