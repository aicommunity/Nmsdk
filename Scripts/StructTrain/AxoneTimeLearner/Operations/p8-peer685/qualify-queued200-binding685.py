"""Qualify construction on original started50/100; never invent a queued200 ID."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer685-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('binding685_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_queued200_binding_qualification' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['models_allowed'] is P['new_claims_allowed'] is P['new_tickets_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite_metadata_qualification')
ctx=support.PeerControl(685,Path(__file__),P,source_files=5)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
OLD=BASE+'P8/frozen-evaluation-bindings-v1/evaluation616619-bindings.json'
DECL=BASE+'protocols/P8-frozen-evaluation620-binding-v1.json'


def worker():
    result=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
                queued200_execution_identity_created=False,scientific_completion_attested=False)
    try:
        own,_=ctx.declaration();cache={}
        def raw(path):
            if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
            return cache[path]
        import p8_actual_frozen_binding as binding
        original=json.loads(raw(DECL));definitions=original['source_cases']
        expected=json.loads(raw(OLD))
        support.need(binding.record(raw(OLD))==dict(bytes=45380,
            sha256='ed3ab27960244daed9d4ef0e7c28722a335e2da943dcc3b42c5cd85eefeda98c'),'immutable_original620_binding')
        actual=binding.build(definitions,raw,outstanding_unstarted_spans_ms=[200])
        support.need(actual==expected,'all_original620_fields_exactly_equal')
        subset=binding.build([definitions[0]],raw,outstanding_unstarted_spans_ms=[100,200])
        support.need(subset['cases']=={k:v for k,v in expected['cases'].items() if v['span_ms']==50} and
            subset['nodes']=={'AQUA3060':expected['nodes']['AQUA3060']},'single_case_subset_preserves_all_original_fields')
        faults=[]
        def reject(name,defs,remaining,reader=raw):
            try:binding.build(defs,reader,outstanding_unstarted_spans_ms=remaining)
            except (ValueError,KeyError,FileNotFoundError):faults.append(name)
            else:raise ValueError('accepted_fault_'+name)
        reject('duplicate_span',[definitions[0],definitions[0]],[200])
        reject('started_span_declared_unstarted',definitions,[50,200])
        wrong=copy.deepcopy(definitions);wrong[0]['node']='MINIPC'
        reject('wrong_execution_node',wrong,[200])
        wrong=copy.deepcopy(definitions);wrong[0]['source_root']='0'*40
        reject('wrong_source_commit',wrong,[200])
        for suffix in ('first-native-claim.json','gate-specification.json','native-gate/process/owned-process.json'):
            def corrupt(path,suffix=suffix):
                value=raw(path)
                return value+b' ' if path.endswith('/'+suffix) else value
            reject('changed_'+suffix,definitions,[200],corrupt)
        queued=copy.deepcopy(definitions[0]);queued['span_ms']=200
        requested=[]
        def absent200(path):
            if 'p8-frozen-evaluation616-span200-startup-01/' in path:
                requested.append(path);raise FileNotFoundError('actual200_startup_receipt_required')
            return raw(path)
        reject('unstarted200_without_actual_receipt',[queued],[],absent200)
        support.need(len(requested)==1 and len(faults)==8,'all_negative_controls_and_no_fabricated200_identity')
        support.need(binding.build(definitions,raw,outstanding_unstarted_spans_ms=[200])==expected,
            'original_immutable_bindings_unchanged_after_faults')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_cases_preserved=2,single_case_subset_preserved=True,faults_rejected=faults,
            queued200_requires_actual_startup_receipts=True,production_archive_consumer_admitted=False,
            verified_blob_records={path:binding.record(value) for path,value in cache.items()})
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
