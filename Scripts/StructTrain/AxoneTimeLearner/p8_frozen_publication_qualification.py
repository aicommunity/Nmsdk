"""Metadata controls against real616/619 claims; no fake scientific acceptance."""
import copy
from pathlib import Path
from types import SimpleNamespace
import traceback

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
WORKSPACE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen-evaluation-bindings-v1/evaluation616619-bindings.json'


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen_publication_qualification_'+reason)


def realm_refusals(support,archive,engine):
    """An invalid metadata fixture must stop at its missing permanent claim.

    Borrow only a genuinely closed own controller, never fabricate closure or
    produce a positive archive. Zero-key claims must be absent in both realms.
    """
    primary=D/'NativeChecks/p8-traincal562-n15-span200-r01-cohost-01'
    identity=support.read(primary/'owned-job/owned-process.json')
    request=support.read(primary/'owned-job/request.json')
    limits={k:request[k] for k in ('memory_bytes','maximum_processes','maximum_wall_seconds')}
    fixture=SimpleNamespace(origin_primary=str(primary),owner_identity=identity,execution_node='AQUA3060',
        physical_execution_sha256='0'*64)
    results=[]
    for realm,explicit in (('P8PrivateTrainCal',False),('P8PostCalEvaluation',True)):
        missing=D/'PrimaryClaims'/realm/('0'*64)/'first-native-claim.json'
        need(not missing.exists(),'zero_key_fixture_must_not_shadow_an_allocation')
        contract=SimpleNamespace(actor_expected=archive.actor_expected,OWNER_LIMITS=limits,
            claim_scope=lambda *args:None) # Deliberately invalid fixture, expected refusal only.
        if explicit:contract.CLAIM_REALM=realm
        try:engine.publish_case(SimpleNamespace(node='AQUA3060'),support,{'nodes':{'AQUA3060':{}}},
            None,vars(fixture),D,contract=contract)
        except FileNotFoundError as error:
            need(Path(error.filename)==missing,'wrong_permanent_claim_realm_selected')
            results.append(dict(realm=realm,missing_permanent_claim_rejected=True,archive_created=False))
        else:raise ValueError('p8_frozen_publication_invalid_fixture_accepted')
    return results


def run(ctx,support):
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,archive_published=False,whole_archive_path_qualified=False)
    try:
        own,p=ctx.declaration()
        need(p['kind']=='axone_P8_frozen_Evaluation_publication_qualification' and p['schema_version']==1 and
            p['node']==ctx.node and p['execution_stage']==(616 if ctx.node=='AQUA3060' else 619) and
            p['Native_allowed'] is p['models_allowed'] is p['new_claims_allowed'] is p['new_tickets_allowed'] is False,
            'specific_metadata_qualification')
        import p8_frozen_evaluation_archive as archive
        import p8_cohort_case_publication as engine
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],WORKSPACE);path=ctx.own/'frozen-evaluation-bindings.json'
        with path.open('xb') as stream:stream.write(raw)
        binding=archive.bindings(path);node=binding['nodes'][ctx.node]
        source_dir=C/f'p8-peer{p["execution_stage"]}-source-01'
        need(support.read(source_dir/'source.json')==node['source'],'same_original_source_descriptor')
        for item in node['source']['files']:
            need((source_dir/item['name']).read_bytes()==ctx.blob(source_dir/'git-receiver',
                node['source']['root_commit'],item['workspace_path']),'every_original_Git_source_byte')
        results=[]
        for expected in binding['cases'].values():
            if expected['execution_node']!=ctx.node:continue
            primary=Path(expected['origin_primary']);original=archive.claim_scope(primary,expected,node)
            for name,value in expected['frozen_records'].items():need(support.record(primary/name)==value,'every_original_static_case_byte')
            faults=[]
            edits=[('TrainCal_kind',lambda x:x.__setitem__('kind','axone_P8_private_TrainCal_first_physical_claim')),
                ('source_root',lambda x:x.__setitem__('producer_root','0'*40)),
                ('owner_PID',lambda x:x['original_coordinator']['identity'].__setitem__('pid',0)),
                ('owned_budget',lambda x:x['original_coordinator']['kernel_limits'].__setitem__('memory_bytes',7*1024**3)),
                ('Train',lambda x:x.__setitem__('Train_allowed',True)),
                ('Cal',lambda x:x.__setitem__('Cal_allowed',True)),
                ('parent_inputs',lambda x:x['original_parent_inputs'].pop()),
                ('gate_bytes',lambda x:x['original_gate_specification'].__setitem__('sha256','0'*64)),
                ('aggregate',lambda x:x['aggregate_cohort_binding'].__setitem__('sha256','0'*64))]
            for label,edit in edits:
                changed=copy.deepcopy(original);edit(changed)
                try:archive.claim_scope(primary,expected,node,changed)
                except ValueError:faults.append(label)
                else:raise ValueError('p8_frozen_publication_bad_claim_accepted_'+label)
            try:archive.terminal(primary,binding_path=path)
            except (ValueError,FileNotFoundError):unpublished_rejected=True
            else:raise ValueError('p8_frozen_publication_unpublished_origin_accepted')
            results.append(dict(attempt_id=expected['attempt_id'],actual_claim_scope_verified=True,
                original_static_files_verified=len(expected['frozen_records']),claim_faults_rejected=faults,
                unpublished_origin_rejected=unpublished_rejected,scientific_data_read=False))
        need(len(results)==1,'one_started_original_case_on_this_host')
        realms=realm_refusals(support,archive,engine) if ctx.node=='AQUA3060' else []
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=results,
            permanent_realm_refusal_controls=realms,original_Git_source_files_verified=14,
            critical_source_records={r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
                (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1','p8_frozen_publication_qualification.py')})
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1
