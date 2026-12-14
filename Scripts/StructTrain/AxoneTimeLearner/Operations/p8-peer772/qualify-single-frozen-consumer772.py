"""Qualify selected archive admission on actual50, never invent a started200."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer772-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_single_frozen_consumer_qualification772' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')),
    'model_free_consumer_qualification')
ctx=support.PeerControl(772,Path(__file__),P,source_files=11)
OLD='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen-evaluation-bindings-v1/evaluation616619-bindings.json'


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def rec(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def worker():
    result=dict(complete=False,models_executed=False,new_claims_created=False,new_reservations_created=False,
        queued200_identity_created=False,production200_binding_admitted=False,production_archive_published=False)
    try:
        own,_=ctx.declaration()
        import p8_actual_frozen_binding as builder
        import p8_frozen_evaluation_archive as archive
        original_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],OLD)
        support.need(rec(original_raw)==archive.BINDING_RECORD,'unchanged_original620_record')
        original=json.loads(original_raw);old=ctx.out/'original620.json';old.write_bytes(original_raw)
        support.need(archive.bindings(old)==original,'original_two_case_default_regression')
        attempt='p8-evaluation613-n15-span50-r01-seq-01'
        actual=original['cases'][attempt]
        selected=copy.deepcopy(original)
        selected.update(cases={attempt:copy.deepcopy(actual)},nodes={'AQUA3060':copy.deepcopy(original['nodes']['AQUA3060'])},
            outstanding_unstarted_spans_ms=[100,200])
        selected_raw=encoded(selected);path=ctx.out/'selected-actual50.json';path.write_bytes(selected_raw)
        authority=dict(kind='axone_P8_single_started_frozen_binding_authority',schema_version=1,span_ms=50,
            binding_record=rec(selected_raw),admission_record=actual['admission_Git_record'])
        view=archive.SelectedContract(authority)
        support.need(view.bindings(path)==selected and selected['cases'][attempt]==actual and
            view.BINDING_RECORD==rec(selected_raw),'selected_actual50_preserves_every_original_case_field')
        faults=[]
        def reject(name,call,contains=None):
            try:call()
            except (ValueError,KeyError,FileNotFoundError) as error:
                if contains is not None:support.need(contains in str(error),'fault_failed_at_expected_boundary_'+name)
                faults.append(name)
            else:raise ValueError('accepted_fault_'+name)
        reject('subset_not_implicitly_admitted_by_legacy_pin',lambda:archive.bindings(path),'exact_published620_binding')
        payload=ctx.out/'payload-protocol-does-not-authorize';payload.mkdir()
        (payload/'protocol.json').write_bytes(encoded(dict(selected_frozen_binding=authority)))
        copied=payload/'cohort-binding.json';copied.write_bytes(selected_raw)
        reject('protocol_inside_archive_is_not_consumer_authority',lambda:archive.bindings(copied),'exact_published620_binding')
        changed=ctx.out/'changed-binding.json';changed.write_bytes(selected_raw+b' ')
        reject('one_byte_change',lambda:view.bindings(changed),'exact_independently_admitted_single_binding')
        for key,value in [('sha256','0'*64),('bytes',len(selected_raw)+1)]:
            wrong=copy.deepcopy(authority);wrong['binding_record'][key]=value
            reject('wrong_trusted_'+key,lambda wrong=wrong:archive.SelectedContract(wrong).bindings(path),'exact_independently_admitted_single_binding')
        wrong=copy.deepcopy(authority);wrong['span_ms']=200
        reject('actual50_cannot_be_admitted_as200',lambda:archive.SelectedContract(wrong).bindings(path),'one_started_case_only')
        wrong=copy.deepcopy(authority);wrong['kind']='from_untrusted_payload'
        reject('wrong_authority_role',lambda:archive.SelectedContract(wrong).bindings(path),'declared_single_case_authority')
        wrong=copy.deepcopy(authority);wrong['admission_record']['sha256']='0'*64
        reject('wrong_frozen_admission',lambda:archive.SelectedContract(wrong).bindings(path),'specific_original_queue_and_frozen_admission')
        def semantic_fault(name,edit):
            value=copy.deepcopy(selected);edit(value);raw=encoded(value)
            file=ctx.out/(name+'.json');file.write_bytes(raw)
            auth=copy.deepcopy(authority);auth['binding_record']=rec(raw)
            reject(name,lambda:archive.SelectedContract(auth).bindings(file))
        semantic_fault('extra_real_case',lambda d:d['cases'].update({k:v for k,v in original['cases'].items() if k!=attempt}))
        semantic_fault('extra_real_node',lambda d:d['nodes'].update(MINIPC=original['nodes']['MINIPC']))
        semantic_fault('invented_scientific_acceptance',lambda d:d.update(scientific_completion_attested=True))
        semantic_fault('models_executed_flag',lambda d:d.update(models_executed=True))
        semantic_fault('new_claim_flag',lambda d:d.update(new_claims_created=True))
        semantic_fault('new_reservation_flag',lambda d:d.update(new_reservations_created=True))
        semantic_fault('wrong_unstarted_scope',lambda d:d.update(outstanding_unstarted_spans_ms=[]))
        semantic_fault('wrong_source_root',lambda d:d['cases'][attempt].update(source_root='0'*40))
        semantic_fault('wrong_source_bin',lambda d:d['cases'][attempt].update(source_bin='0'*40))
        semantic_fault('wrong_origin',lambda d:d['cases'][attempt].update(origin_primary=str(Path(r'E:\Other')/attempt)))
        semantic_fault('missing_actual_native_pid',lambda d:d['cases'][attempt]['native_identity'].update(pid=None))
        semantic_fault('missing_actual_creation_time',lambda d:d['cases'][attempt]['native_identity'].update(creation_filetime=''))
        semantic_fault('wrong_actual_job',lambda d:d['cases'][attempt]['native_identity'].update(job_name='other'))
        # A caller's later mutation must not change the pinned selected contract.
        isolated=copy.deepcopy(authority);safe=archive.SelectedContract(isolated);isolated['binding_record']['sha256']='0'*64
        support.need(safe.bindings(path)==selected,'caller_mutation_does_not_change_authority')
        requested=[]
        definition=dict(span_ms=200,stage=616,node='AQUA3060',source_root=actual['source_root'],source_bin=actual['source_bin'])
        def absent200(name):requested.append(name);raise FileNotFoundError('actual200_receipt_required')
        reject('unstarted200_without_actual_receipt',lambda:builder.build([definition],absent200,outstanding_unstarted_spans_ms=[]),'actual200_receipt_required')
        support.need(requested==['Docs/StructTrain/AxoneTimeLearner/Attempts/p8-frozen-evaluation616-span200-startup-01/raw-inventory.json'],
            'no_execution_identity_constructed_before_start')
        # Critical ownership/capture checks remain the already qualified implementation.
        origin=C/'p8-peer624-source-01'
        support.need(support.record(origin/'source.json')==P['original624_source_record'],'qualified_original624_source')
        descriptor=support.read(origin/'source.json')
        support.need(descriptor['root_commit']=='b2a56c1744ae7ef7379d1c3096dc7c8794eb9f88','specific_original_publisher')
        entry=next(r for r in descriptor['files'] if r['name']=='p8_frozen_evaluation_archive.py')
        support.need(support.record(origin/entry['name'])=={k:entry[k] for k in ('bytes','sha256')},'original624_archive_bytes')
        old_ast=ast.parse((origin/entry['name']).read_bytes());new_ast=ast.parse((OWN/entry['name']).read_bytes())
        functions=['need','claim_scope','frozen_context','publication_scope','capture']
        for name in functions:
            before=next(n for n in old_ast.body if isinstance(n,ast.FunctionDef) and n.name==name)
            after=next(n for n in new_ast.body if isinstance(n,ast.FunctionDef) and n.name==name)
            support.need(ast.dump(before,include_attributes=False)==ast.dump(after,include_attributes=False),'unchanged_critical_function_'+name)
        before=next(n for n in old_ast.body if isinstance(n,ast.FunctionDef) and n.name=='terminal')
        after=copy.deepcopy(next(n for n in new_ast.body if isinstance(n,ast.FunctionDef) and n.name=='terminal'))
        support.need(after.args.kwonlyargs[-1].arg=='binding_authority' and after.args.kw_defaults[-1].value is None,
            'terminal_only_explicit_binding_authority_argument')
        after.args.kwonlyargs.pop();after.args.kw_defaults.pop()
        selection=next(n for n in after.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='binding' for t in n.targets))
        support.need(len(selection.value.keywords)==1 and selection.value.keywords[0].arg=='authority' and
            isinstance(selection.value.keywords[0].value,ast.Name) and selection.value.keywords[0].value.id=='binding_authority',
            'terminal_only_forwards_explicit_authority')
        selection.value.keywords=[]
        support.need(ast.dump(before,include_attributes=False)==ast.dump(after,include_attributes=False),'all_other_terminal_checks_unchanged')
        # Verify the exact sealer dispatch resolves the colocated consumer policy.
        fixture=ctx.out/'sealer-dispatch-fixture';fixture.mkdir()
        for name in ('p8_frozen_evaluation_archive.py','Seal-Server15Attempt.py'):shutil.copyfile(OWN/name,fixture/name)
        (fixture/'protocol.json').write_bytes(encoded(dict(selected_frozen_binding=authority)))
        admitted=support.load('p8_selected_policy_fixture772',fixture/'p8_frozen_evaluation_archive.py')
        support.need(admitted.bindings(path)==selected,'colocated_consumer_policy_is_selected')
        reject('selected_policy_does_not_fall_back_to_old_two_cases',lambda:admitted.bindings(old),'exact_independently_admitted_single_binding')
        unbound=fixture/'unstarted-case';unbound.mkdir()
        (unbound/'result.json').write_bytes(encoded(dict(kind='axone_P8_frozen_Evaluation_case')))
        (unbound/'cohort-binding.json').write_bytes(selected_raw)
        sealer=support.load('p8_selected_sealer_fixture772',fixture/'Seal-Server15Attempt.py')
        reject('sealer_dispatch_rejects_unbound_case_after_policy_resolution',lambda:sealer.terminal(unbound,'native'),
            'one_of_two_actually_started_Evaluations')
        support.need(archive.bindings(old)==original and view.bindings(path)==selected and len(faults)==24 and len(set(faults))==24,
            'all_controls_and_original_bindings_preserved')
        support.need(support.record(origin/'source.json')==P['original624_source_record'] and
            support.record(origin/entry['name'])=={k:entry[k] for k in ('bytes','sha256')},'original_sources_unchanged_after_qualification')
        ctx.declaration()
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original620_cases_preserved=2,actual50_subset_preserved=True,faults_rejected=faults,
            unchanged_critical_functions=functions,sealer_policy_dispatch_verified=True,
            terminal_checks_unchanged_except_explicit_binding_selection=True,
            unchanged_original_binding_record=rec(original_raw),actual50_fixture_record=rec(selected_raw),
            selected_authority_is_consumer_policy_not_archive_payload=True,
            qualification_does_not_admit_actual200_before_its_start=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
