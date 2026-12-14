"""Bind actual722/723 Jobs and exercise peer immutable scope on exact copies."""
import copy
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer724-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_archive as base
import p8_activity_peer_archive as peer
import p8_server15_cohost_resources as actors
P=support.read(OWN/'protocol.json');peer.validate_profile(P)
support.need(P['kind']=='axone_P8_MINIPC_activity_actual_binding' and P['node']=='MINIPC',
    'actual_pair_metadata_only')
ctx=support.PeerControl(724,Path(__file__),P,source_files=P['source_files'])
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
CENTRAL=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    result=dict(complete=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,whole_closed_peer_archive_qualified=False,scientific_reading_attested=False)
    try:
        own,_=ctx.declaration();cases=[];faults=[]
        for definition in P['cases']:
            stage=definition['stage'];method=definition['method']
            case='p8s_span50_r01_same_o7_uniform_activity_'+method+'_seq'
            attempt='p8-activity691-n8-span50-r01-uniform-activity-'+method+'-01'
            primary=Path(r'D:\Nmsdk-AxoneTimeLearner-Activity691')/('production'+str(stage))/attempt
            admission=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-activity691/cases/'+case+'/admission.json'))
            support.need(support.read(primary/'accepted-admission.json')==admission,'original691_admission')
            first=support.read(primary/'first-native-claim.json')
            owner=support.read(primary/'owned-job/owned-process.json')
            native=support.read(primary/'native-gate/process/owned-process.json')
            support.need(owner==first['original_coordinator']['identity'] and
                all(owner[k]==definition['owner'][k] for k in ('pid','creation_filetime')) and
                all(native[k]==definition['native'][k] for k in ('pid','creation_filetime')),'specific_actual_original_actors')
            observed_owner=actors.actor(primary/'owned-job',base.actor(owner),base.OWNER)
            observed_native=actors.actor(primary/'native-gate/process',base.actor(native),base.NATIVE)
            support.need(observed_owner['state']==observed_native['state']=='running','both_actual_kernel_Jobs_live')
            source=support.read(primary/'execution-context/source.json')
            support.need((primary/'execution-context/source.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-activity722723-startup/'+str(stage)+'/execution-context/source.json'),'Git_pinned_actual_source_descriptor')
            support.need(source['root_commit']==P['original_producer_root'] and
                source['bin_commit']==P['original_producer_bin'] and len(source['files'])==17,'specific_actual_source_context')
            pack=C/('p8-peer'+str(stage)+'-source-01')/'root.pack'
            declared=next(r for r in source['packs'] if r['repository_path']=='')
            support.need(support.record(pack)=={k:declared[k] for k in ('bytes','sha256')} and declared['bytes']<=1024**2,
                'original_finite_producer_Git_pack')
            with pack.open('rb') as stream:ctx.command('-C',str(ctx.receiver),'index-pack','--stdin',stdin=stream)
            for row in source['files']:
                path=primary/'execution-context'/row['name']
                support.need(support.record(path)=={k:row[k] for k in ('bytes','sha256')} and
                    path.read_bytes()==ctx.blob(ctx.receiver,source['root_commit'],row['workspace_path']),
                    'every_actual_producer_source_matches_Git')
            support.need((primary/'inputs/runtime-case.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                admission['generated_config_workspace_path']),'exact_published_runtime_configuration')
            names=['accepted-admission.json','runtime.json','case-launch.json','first-native-claim.json','gate-specification.json',
                'owned-job/owned-process.json','owned-job/request.json','owned-job/limits-before-exec.json',
                'native-gate/process/owned-process.json','native-gate/process/request.json','native-gate/process/limits-before-exec.json',
                'inputs/runtime-case.json','inputs/receiver-reference.json']
            expected=dict(case_id=case,attempt_id=attempt,origin_primary=str(primary),admission=admission,source=source,
                owner_identity=owner,native_identity=native,frozen_records={n:support.record(primary/n) for n in names})
            actual_first,actual_spec=base.immutable_scope(primary,expected,execution_node='MINIPC')
            # Only immutable metadata and the original inputs are copied. The
            # active producer, SDK and its future receipt files stay untouched.
            fixture=ctx.out/('immutable-scope-'+str(stage));fixture.mkdir(exist_ok=False)
            for name in names:
                target=fixture/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(primary/name,target)
            rpc=fixture/'capacity-rpc';rpc.mkdir(exist_ok=False)
            readback=first['fresh_central_capacity_readback']
            for name in ('request','response'):
                path=Path(readback[name]['path'])
                support.need(path.is_relative_to(CENTRAL/'Controls/p8-activity50-capacity714-01') and
                    support.record(path)=={k:readback[name][k] for k in ('bytes','sha256')},'exact_actual_dispatch_wire')
                shutil.copyfile(path,rpc/(name+'.json'))
            shutil.copyfile(CENTRAL/'Controls/p8-activity50-capacity714-01/service-ready.json',rpc/'service-ready.json')
            verified_first,verified_spec=peer.immutable_scope(fixture,expected)
            support.need((verified_first,verified_spec)==(actual_first,actual_spec),'public_peer_scope_returns_actual_pair')
            for key,bad in [('physical_execution_sha256','0'*64),('execution_node','AQUA3060')]:
                changed=copy.deepcopy(expected);changed['admission'][key]=bad
                try:peer.immutable_scope(fixture,changed)
                except ValueError:faults.append(case+':'+key)
                else:raise ValueError('bad_actual_scope_accepted_'+key)
            expected.update(startup_owner_observation=observed_owner,startup_native_observation=observed_native,
                loaded_runtime_provenance_attested=False,scientific_reading_complete=False)
            cases.append(expected)
        binding=dict(kind='axone_P8_activity_execution_bindings',schema_version=1,profile='activity_TrainCal',
            execution_node='MINIPC',cases=cases,scientific_completion_attested=False)
        support.save(ctx.out/'bindings.json',binding)
        base.bindings(ctx.out/'bindings.json',trusted_record=support.record(ctx.out/'bindings.json'),execution_node='MINIPC')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=2,
            all_four_actors_observed_kernel_live=True,public_peer_immutable_scope_qualified=True,
            actual_scope_faults_rejected=faults,binding=support.ref(ctx.out/'bindings.json'),
            peer_archive_source_record=support.record(OWN/'p8_activity_peer_archive.py'),
            base_archive_source_record=support.record(OWN/'p8_activity_case_archive.py'),
            central_AQUA_regression_and_whole_closed_peer_still_required=True,full_P8_accepted=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
