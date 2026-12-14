"""Bind only actually running698/699 activity cases; no model or new claim."""
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer700-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('binding700_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_actual_activity_pair_binding' and P['Native_allowed'] is
    P['new_claims_allowed'] is P['new_tickets_allowed'] is False,'actual_pair_metadata_only')
ctx=support.PeerControl(700,Path(__file__),P,source_files=14)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity691/cases/'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'


def worker():
    value=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
        scientific_completion_attested=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_case_archive as contract
        import p8_server15_cohost_resources as actors
        cases=[]
        for definition in P['cases']:
            method=definition['method'];case=f'p8s_span25_r01_same_o7_uniform_activity_{method}_seq'
            attempt=f'p8-activity691-n15-span25-r01-uniform-activity-{method}-01'
            primary=D/'Cohorts/p8-activity691-aqua3060-01'/attempt
            a=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+case+'/admission.json'))
            support.need(support.read(primary/'accepted-admission.json')==a,'same_actual_published_admission')
            first=support.read(primary/'first-native-claim.json')
            owner=support.read(primary/'owned-job/owned-process.json')
            native=support.read(primary/'native-gate/process/owned-process.json')
            support.need(owner==first['original_coordinator']['identity'] and
                owner['pid']==definition['owner_pid'] and owner['creation_filetime']==definition['owner_ft'] and
                native['pid']==definition['native_pid'] and native['creation_filetime']==definition['native_ft'],
                'specific_observed_owner_and_native_not_invented')
            observed_owner=actors.actor(primary/'owned-job',contract.actor(owner),contract.OWNER)
            observed_native=actors.actor(primary/'native-gate/process',contract.actor(native),contract.NATIVE)
            support.need(observed_owner['state']==observed_native['state']=='running','actual_live_original_jobs')
            source=support.read(primary/'execution-context/source.json')
            support.need(source['root_commit']==P['original_producer_root'] and
                source['bin_commit']==P['original_producer_bin'] and len(source['files'])==11 and
                first['producer_root']==source['root_commit'] and first['producer_bin']==source['bin_commit'],
                'same_exact_executed_source_context')
            for row in source['files']:
                path=primary/'execution-context'/row['name']
                support.need(support.record(path)=={k:row[k] for k in ('bytes','sha256')} and
                    path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),
                    'every_executed_source_matches_Git')
            actual=(primary/'inputs/runtime-case.json').read_bytes()
            support.need(actual==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],a['generated_config_workspace_path']),
                         'same_exact_published_runtime_configuration')
            names=['accepted-admission.json','runtime.json','case-launch.json','first-native-claim.json','gate-specification.json',
                'owned-job/owned-process.json','owned-job/request.json','owned-job/limits-before-exec.json',
                'native-gate/process/owned-process.json','native-gate/process/request.json','native-gate/process/limits-before-exec.json',
                'inputs/runtime-case.json','inputs/receiver-reference.json']
            expected=dict(case_id=case,attempt_id=attempt,origin_primary=str(primary),admission=a,source=source,
                owner_identity=owner,native_identity=native,frozen_records={n:support.record(primary/n) for n in names})
            contract.immutable_scope(primary,expected)
            expected.update(startup_owner_observation=observed_owner,startup_native_observation=observed_native,
                loaded_runtime_provenance_attested=False,scientific_reading_complete=False)
            cases.append(expected)
        binding=dict(kind='axone_P8_activity_execution_bindings',schema_version=1,profile='activity_TrainCal',
            execution_node='AQUA3060',cases=cases,scientific_completion_attested=False)
        saved=support.save(ctx.out/'bindings.json',binding)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=2,
            binding=saved,all_four_actors_observed_live=True,loaded_runtime_provenance_attested=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
