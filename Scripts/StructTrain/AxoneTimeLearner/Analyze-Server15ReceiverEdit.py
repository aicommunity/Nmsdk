"""Independently read back receiving-bank edits, protected models and replayed waveforms."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,expected,name):
    require(sha(path)==expected,'receiver_edit_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def checked_identity(value,canonical):
    require(value['valid'] is True and value['diagnostics']==[] and value['sha256']==canonical(value['model']),'receiver_edit_identity_invalid')
    nodes=value['model']['nodes'];require(len({n['path'] for n in nodes})==len(nodes),'receiver_edit_duplicate_nodes');return value['sha256']

def bank(value,index,scalar):
    prefix=f'$.Dendrite{index}_1';nodes={n['path']:n for n in value['model']['nodes']}
    count=scalar(nodes[prefix],'NumExcitatorySynapses','signed_integer')
    synapses=[nodes.get(f'{prefix}.ExcSynapse{i}') for i in range(1,count+1)]
    require(count>0 and all(synapses),'receiver_edit_bank_inventory')
    require({p for p in nodes if re.fullmatch(re.escape(prefix)+r'\.ExcSynapse[1-9][0-9]*',p)}=={n['path'] for n in synapses},'receiver_edit_extra_synapse')
    resistance=[scalar(n,'Resistance','binary64') for n in synapses]
    require(all(v==resistance[0] and math.isfinite(v) and v>0 for v in resistance),'receiver_edit_nonuniform_bank')
    return count,resistance[0],synapses

def protected_model(value,mode):
    model=copy.deepcopy(value['model']);prefix='$.Dendrite1_1'
    def owned(path):return bool(re.fullmatch(re.escape(prefix)+r'\.ExcSynapse[1-9][0-9]*',path))
    if mode=='ns':
        model['nodes']=[n for n in model['nodes'] if not owned(n['path'])]
        node=next(n for n in model['nodes'] if n['path']==prefix);del node['parameters']['NumExcitatorySynapses']
        node['child_order']=[name for name in node['child_order'] if not owned(prefix+'.'+name)]
        model['bindings']=[b for b in model['bindings'] if not
            ((b['target'].endswith(':Input') and owned(b['target'][:-6]) and b['kind']=='stimulus_port' and b['source']=='first') or
             (b['source'].endswith(':Output') and owned(b['source'][:-7]) and b['target']==prefix+'.ExcChannel:SynapticInputs'))]
        for cache in model['caches']:
            if owned(cache['path']):require(cache=={'path':cache['path'],'cached_channels':[],'cached_membranes':[]},'receiver_edit_unsupported_synapse_cache')
        model['caches']=[c for c in model['caches'] if not owned(c['path'])]
    else:del next(n for n in model['nodes'] if n['path']==prefix+'.ExcSynapse1')['parameters']['Resistance']
    return model

def audit_edit(value,mode,canonical,helpers):
    before,after,preview=(value[name] for name in ('before_identity','after_identity','preview_identity'))
    for identity in (before,after,preview):checked_identity(identity,canonical)
    require(value['status']==0 and value['model_may_have_changed'] is True and value['no_op'] is False and after==preview,'receiver_edit_not_applied_as_previewed')
    count,resistance,_=bank(before,1,helpers.scalar);require((count,resistance)==(1,86e6),'receiver_edit_initial_bank_changed')
    count,resistance,synapses=bank(after,1,helpers.scalar)
    require((count,resistance)==((2,86e6) if mode=='ns' else (1,43e6)),'receiver_edit_effective_candidate_changed')
    require(bank(after,2,helpers.scalar)[:2]==(1,86e6),'receiver_edit_reference_bank_changed')
    require(protected_model(before,mode)==protected_model(after,mode),'receiver_edit_unrequested_semantic_change')
    if mode=='ns':
        reference=copy.deepcopy(bank(before,1,helpers.scalar)[2][0]);reference.pop('path')
        for node in synapses:
            actual=copy.deepcopy(node);actual.pop('path');require(actual==reference,'receiver_edit_new_synapse_physics_changed')
    admission=value['integration_admission'];require(admission['valid'] is True and admission['reason']=='' and admission['maximum_terminal_amplitude']==1,'receiver_edit_candidate_not_admitted')
    require(admission['channels'] and all(c['finite'] is True and math.isfinite(c['maximum_conductance']) and c['maximum_conductance']>=0 and
            math.isfinite(c['maximum_step_gain']) and 0<=c['maximum_step_gain']<2 for c in admission['channels']),'receiver_edit_invalid_channel_bounds')
    return {'mode':mode,'synapses_after':count,'resistance_after_ohm':resistance,'protected_physics_equal':True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','conduction-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','conduction-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_receiving_bank_archive');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_receiver_edit_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_receiver_edit_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'model_executed':False,'training':False,'full_P2_accepted':False,'archive_id':args.archive_id}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status'];require(status['role']=='native' and status['validity']=='valid' and
            status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed' and
            status['process_evidence']['runtime_provenance']=='loaded_files_captured' and status['process_evidence']['cooperative_capture']=='completed','valid_captured_receiver_edit_gate_required')
        gate=data/pointer['attempt_relative'];protocol=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json');verdict=read(gate/'result.json')
        require(protocol['kind']=='axone_receiver_edit_contract' and verdict['expected_cases']==8,'full_receiver_edit_contract_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        closure=source_closure(source);require(closure==runtime['source_closure'],'receiver_edit_sdk_changed')
        helpers=module(args.conduction_helper,args.conduction_helper_sha256,'axon_receiver_edit_scalar')
        folder=gate/'native-gate/native/AxoneReceiverEdit'
        cases=[('SynapseCountEditPreservesSharedSourceOtherReceiverAndFixedReference','edit',0,'ns'),
               ('ResistanceEditUsesActualExternalPortsAndKeepsReference','edit',0,'rs'),
               ('RejectsUnsafeResistanceBeforeWritingLiveReceiver','unsafe',1,None),
               ('LeaseLossAfterApplyRestoresCompleteOldIdentityAndLinks','rollback',2,None),
               ('StaleRevisionAndChangedReferenceAreRejected','stale',1,None),('StaleRevisionAndChangedReferenceAreRejected','reference',1,None),
               ('ForeignSynapseOutputConsumerRejectsBankReplacement','Output',1,None),('ForeignSynapseOutputConsumerRejectsBankReplacement','OutInCopy',1,None),
               ('MissingLeaseCheckCannotApplyEvenNoOp','missing_lease',1,None),('NoOpDoesNotRebuildPhysicalGraph','noop',0,None)]
        require({f'AxoneReceiverEdit.{name}' for name,_,_,_ in cases}==set(protocol['expected_test_ids']),'receiver_edit_case_inventory_changed')
        expected={name+'_'+step+'.json' for name,step,_,_ in cases};require({p.name for p in folder.glob('*.json')}==expected,'receiver_edit_artifact_inventory')
        rows=[]
        for name,step,expected_status,mode in cases:
            path=folder/(name+'_'+step+'.json');value=read(path)
            require(value['kind']=='axone_receiving_bank_edit_check' and value['schema_version']==1 and value['step']==step and
                    value['status']==expected_status and value['training'] is False and value['scientific_verdict'] is None,'receiver_edit_status_or_claim_changed')
            for participant in ('source','other'):
                before,after=(value[f'{participant}_identity_{side}'] for side in ('before','after'))
                checked_identity(before,canonical_model_sha256);checked_identity(after,canonical_model_sha256);require(before==after,'receiver_edit_protected_participant_changed:'+participant)
            row={'case':name,'step':step,'status':expected_status,'source_unchanged':True,'other_receiver_unchanged':True,'metadata_sha256':sha(path)}
            if mode:row.update(audit_edit(value,mode,canonical_model_sha256,helpers))
            elif step=='rollback':
                require(value['rollback_verified'] is True and value['model_may_have_changed'] is False and value['reason'] and
                    value['after_identity']==value['before_identity'],'receiver_edit_rollback_not_exact');checked_identity(value['after_identity'],canonical_model_sha256);row['rollback_exact']=True
            elif step=='noop':
                require(value['no_op'] is True and value['model_may_have_changed'] is False and value['after_identity']==value['before_identity'],'receiver_edit_noop_changed_model')
                checked_identity(value['after_identity'],canonical_model_sha256)
            else:require(value['model_may_have_changed'] is False and value['reason'],'receiver_edit_rejection_changed_live_model')
            rows.append(row)
        stem=cases[0][0];csvs=[folder/(stem+f'_other_wave{i}.csv') for i in (0,1)]
        require({p.name for p in folder.glob('*.csv')}=={p.name for p in csvs},'receiver_edit_waveform_inventory')
        traces=[helpers.trace(path,2000,.3,['tick','time','source','other_soma1']) for path in csvs]
        require(traces[0]==traces[1],'receiver_edit_other_actual_waveform_changed')
        events=[i for i,v in enumerate(traces[0]['source']) if v>.5 and (i==0 or traces[0]['source'][i-1]<=.5)]
        require(events==[20,180] and set(traces[0]['source'])=={0.,1.},'receiver_edit_actual_stimulus_changed')
        require(source_closure(source)==closure,'receiver_edit_analysis_changed_sdk')
        result.update(analysis_complete=True,rows=rows,source_commit=verdict['source_commit'],source_archive_manifest_sha256=pointer['manifest']['sha256'],
                      other_receiver_waveform={'equal':True,'samples':601,'source_onset_ticks':events,'csv_sha256':[sha(p) for p in csvs]},
                      dependency_sha256={'archive_adapter':args.archive_adapter_sha256,'conduction_helper':args.conduction_helper_sha256},
                      claim_scope='Independent semantic bank edits, exact protected source/other model identities, actual other-receiver waveform equality, bounded channel admission and rollback. No full training or global nonlinear stability claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    write(output/'result.json',result);print(json.dumps({'analysis_complete':result['analysis_complete'],'rows':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
