"""Finite admission for three saved managed P8 parents; never train again.

Qualification reconstructs the exact611 packets from published Git inputs.
Admission separately binds a closed qualification and reserves new output
quantity, without consuming the first physical Evaluation claims.
"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
import uuid

MIB,GIB=1024**2,1024**3
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
SCOPE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/postcal-evaluation-preparation-v1/saved-parents611.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
PLACEMENT={50:'AQUA3060',100:'MINIPC',200:'AQUA3060'}
PREPARED=D/'Reviews/p8-postcal611-preparation-01'
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600)
CHILD=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)
PRIMARY=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen_evaluation_'+reason)


def semantics(row):
    span=row['span_ms'];need(span in PLACEMENT,'declared_span')
    need(row['case_id']==f'p8eval_span{span}_r01_same_o7_uniform_managed_seq' and
        row['original_case_id']==f'p8s_span{span}_r01_same_o7_uniform_managed_seq' and
        row['execution_node']==PLACEMENT[span] and row['native_ID']==ID,'case_scope')
    need(row['expected_windows']==266 and row['expected_fresh_imports']==2 and
        row['native_limits']==NATIVE and row['owner_limits']==CHILD and row['primary_limits']==PRIMARY,'complete_budget_and_phases')
    need(row['Train_allowed'] is row['Cal_allowed'] is row['automatic_native_retry_allowed'] is False,'no_retraining_or_retry')
    need(len(row['data_inputs'])==5 and [r['name'] for r in row['data_inputs']]==[
        'P8_export_manifest','P8_external_freeze','P8_frozen_archive','P8_calibration_report','P8_evaluation_phase_packet'],'five_actual_frozen_inputs')
    need(row['parent_TrainCal_physical_sha256'] and len(row['physical_execution_sha256'])==64 and
        row['first_claim']==str(D/'PrimaryClaims/P8PostCalEvaluation'/row['physical_execution_sha256']/'first-native-claim.json'),
        'distinct_postcal_physical_claim')


def context(own,stage,mode):
    import importlib.util
    own=Path(own);sys.path.insert(0,str(own))
    spec=importlib.util.spec_from_file_location('P8_frozen_support',own/'p8_peer_control_support.py')
    support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
    p=support.read(own/'protocol.json')
    need(p['kind']=='axone_P8_saved_parent_evaluation_control' and p['schema_version']==1 and
        p['stage']==stage and p['mode']==mode and p['node']=='AQUA3060' and p['spans_ms']==[50,100,200] and
        p['scope_workspace_path']==SCOPE and p['Native_allowed'] is p['models_allowed'] is
        p['Train_allowed'] is p['Cal_allowed'] is p['first_claim_consumption_allowed'] is False and
        p['new_reservations_allowed'] is (mode=='admit') and
        p['maximum_new_reserved_bytes']==24*GIB and p['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),
        'finite_exact_policy')
    ctx=support.PeerControl(stage,Path(support.read(own/'source.json')['entry_record']['path']),p,source_files=9)
    return ctx,support,p


def runtime(support):
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
    need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],'unchanged_scientific_runtime')
    return manifest


def gather(ctx,support,p):
    own,_=ctx.declaration();runtime(support)
    need(support.record(D/'archive.root.json')==dict(bytes=417,
        sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_15E_root')
    need(support.record(PREPARED/'verification.json')==p['preparation611']['proof'] and
        support.record(PREPARED/'owner.json')==p['preparation611']['owner'],'exact_preparation611')
    prior=support.read(PREPARED/'verification.json');need(prior['complete'] is True and
        prior['models_executed'] is prior['Native_executed'] is prior['Train_reexecuted'] is prior['Cal_reexecuted'] is False and
        support.natural(support.read(PREPARED/'owner.json')),'natural_metadata_only_preparation')
    scope_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],SCOPE)
    scope=json.loads(scope_raw);need([r['span_ms'] for r in scope['cases']]==[50,100,200],'exact_three_parents')
    inputs=ctx.out/'source-inputs';inputs.mkdir(exist_ok=False)
    from p8_common_input_panels import CORPUS_BASE,PANEL_BASE
    from p8_independent_evaluation import BASE as EVALUATION_BASE
    from p8_postcal_phase_preparation import prepare
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    rows=[]
    for parent in scope['cases']:
        span=parent['span_ms']
        paths=[CORPUS_BASE+f'span{span}_f20000.json',PANEL_BASE+f'p8_inputs_span{span}_r01_same_offset7.json',
            EVALUATION_BASE+f'p8_eval_span{span}_r01_same_offset7.json']
        for path in paths:
            target=inputs/path;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path))
        packet,summary=prepare(parent,D,inputs)
        original=next(r for r in prior['cases'] if r['span_ms']==span)
        packet_path=PREPARED/str(span)/'evaluation-phase-packet.jsonl'
        need(support.record(packet_path)=={k:original['packet'][k] for k in ('bytes','sha256')} and
            packet_path.read_bytes()==packet and summary['expected_windows']==266 and summary['expected_fresh_imports']==2,
            'published_code_reconstructs_exact_real611_packet')
        primary=Path(summary['original_primary']);condition=support.read(primary/'inputs/runtime-case.json')
        export=support.read(summary['frozen_inputs']['export-manifest.json']['path'])
        freeze=support.read(summary['frozen_inputs']['evaluation-freeze.json']['path'])
        need(digest(export)==freeze['export_manifest_sha256'],'actual_export_canonical_identity')
        key=condition['planned_physical_execution_sha256']
        physical=digest(dict(kind='axone_p8_post_Cal_Evaluation_physical_case',schema_version=1,
            Train_physical_sha256=key,Cal_physical_sha256=key,fingerprints=export['fingerprints'],
            source_evaluation_record=condition['source_evaluation_record'],
            evaluation_policy='all_IndependentTest_HistoricalReadout_ColdTargetReplay_v1'))
        claim=D/'PrimaryClaims/P8PostCalEvaluation'/physical/'first-native-claim.json'
        need(not claim.parent.exists(),'postcal_first_claim_must_be_unconsumed')
        pairs=[('P8_export_manifest','export-manifest.json'),('P8_external_freeze','evaluation-freeze.json'),
            ('P8_frozen_archive','frozen-archive.json.zlib'),('P8_calibration_report','frozen-calibration-report.json.zlib')]
        data=[dict(name=name,**summary['frozen_inputs'][filename]) for name,filename in pairs]
        data.append(dict(name='P8_evaluation_phase_packet',**support.ref(packet_path)))
        case=f'p8eval_span{span}_r01_same_o7_uniform_managed_seq'
        row=dict(case_id=case,original_case_id=condition['id'],span_ms=span,execution_node=PLACEMENT[span],
            attempt_id=f'p8-evaluation613-n{15 if PLACEMENT[span]=="AQUA3060" else 8}-span{span}-r01-seq-01',
            physical_execution_sha256=physical,parent_TrainCal_physical_sha256=key,first_claim=str(claim),
            accepted_parent_scope=parent,accepted_TrainCal_reading=summary,source_evaluation_record=condition['source_evaluation_record'],
            data_inputs=data,scientific_runtime_fingerprint=FP,native_ID=ID,expected_windows=266,expected_fresh_imports=2,
            native_limits=NATIVE,owner_limits=CHILD,primary_limits=PRIMARY,Train_allowed=False,Cal_allowed=False,
            automatic_native_retry_allowed=False,independent_Test_executed=False,full_P8_accepted=False)
        semantics(row);rows.append(row)
    need(len({r['physical_execution_sha256'] for r in rows})==3,'distinct_physical_evaluations')
    return own,rows


def qualify(rows):
    faults=[]
    edits=[('case',lambda r:r.__setitem__('case_id','another-case')),
        ('node',lambda r:r.__setitem__('execution_node','MINIPC')),
        ('native_ID',lambda r:r.__setitem__('native_ID','Other.Test')),
        ('windows',lambda r:r.__setitem__('expected_windows',265)),
        ('imports',lambda r:r.__setitem__('expected_fresh_imports',1)),
        ('Train',lambda r:r.__setitem__('Train_allowed',True)),
        ('retry',lambda r:r.__setitem__('automatic_native_retry_allowed',True)),
        ('input',lambda r:r['data_inputs'].pop()),
        ('claim',lambda r:r.__setitem__('first_claim','different'))]
    for label,edit in edits:
        row=copy.deepcopy(rows[0]);edit(row)
        try:semantics(row)
        except ValueError:faults.append(label)
        else:raise ValueError('p8_frozen_evaluation_bad_scope_accepted_'+label)
    return faults


def admit(ctx,support,p,own,rows):
    q=p['qualification'];directory=Path(q['directory'])
    need(directory==C/'p8-peer612-aqua3060-01' and support.record(directory/'verification.json')==q['proof'] and
        support.record(directory/'owner.json')==q['owner'],'exact_closed612_qualification')
    verified=support.read(directory/'verification.json')
    need(support.natural(support.read(directory/'owner.json')) and verified['complete'] is True and
        verified['producer_root']==q['producer_root'] and verified['prepared_cases']==rows and
        len(verified['semantic_faults_rejected'])==9,'same_closed_qualified_real_parents')
    critical={r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
        (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')}
    need(critical==verified['critical_source_records'],'same_qualified_control_and_preparation_code')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    old=[]
    for name,amount in [('bound-runtime-control-primary-capacity-v1',96),('p8-local-ten596-capacity-v1',80)]:
        pool=DiskCapacity(C/name);cap=pool.capability
        need(cap['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and cap['volume_serial']=='CC129017' and
            cap['disk_root']==str(D) and cap['capacity_bytes']==amount*GIB,'unchanged_existing_capacity_grant')
        with pool.transaction() as db:
            duplicates=db.execute('SELECT case_id FROM allocations WHERE case_id IN (?,?,?)',[r['case_id'] for r in rows]).fetchall()
            need(not duplicates,'no_old_case_allocation_to_duplicate')
            quantities=pool.quantities(db)
        old.append(dict(directory=str(pool.directory),capability=support.ref(pool.directory/'capability.json'),quantities=quantities))
    required=(96+80+24+64)*GIB;free=shutil.disk_usage(D).free
    need(free>=required,'global_disk_covers_all_grants_plus_headroom')
    support.save(ctx.out/'capacity-preflight.json',dict(existing_grants=old,actual_free_bytes=free,
        required_conservative_free_bytes=required,new_capacity_bytes=24*GIB,old_allocations_released=False))
    pool=DiskCapacity.create(C/'p8-frozen-evaluation613-capacity-v1',D,'7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',24*GIB)
    tickets=pool.reserve_many([dict(attempt_id=r['attempt_id'],case_id=r['case_id'],root_commit=REALM,
        amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native') for r in rows])
    results=[]
    for row in rows:
        ticket=tickets[row['attempt_id']]
        admission=pool.admit(ticket,case_id=row['case_id'],root_commit=REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        directory=ctx.out/row['case_id'];directory.mkdir(exist_ok=False)
        value=dict(row,complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            capacity_ticket=support.ref(ticket),central_capacity_admission=admission,
            generated_config_workspace_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'+row['case_id']+'.json',
            first_claim_consumed=False,scientific_dispatch_admitted=False,
            published_dispatcher_and_node_aggregate_Job_still_required=True)
        results.append(support.save(directory/'admission.json',value))
    need(all(support.record(r['capability']['path'])=={k:r['capability'][k] for k in ('bytes','sha256')} for r in old),
        'old_capabilities_preserved')
    return results


def worker(ctx,support,p,mode):
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,
        Train_executed=False,Cal_executed=False,first_claim_consumed=False,reservations_created=False,full_P8_accepted=False)
    try:
        own,rows=gather(ctx,support,p);faults=qualify(rows)
        if mode=='admit':
            state['admissions']=admit(ctx,support,p,own,rows);state['reservations_created']=True
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],prepared_cases=rows,
            semantic_faults_rejected=faults,scientific_dispatch_admitted=False,
            critical_source_records={r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
                (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')})
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


def main(own,stage,mode):
    ctx,support,p=context(own,stage,mode)
    if sys.argv[1:]==['--worker']:return worker(ctx,support,p,mode)
    return ctx.run()
