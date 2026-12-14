"""Audit managed axonal attempts against primary waves, physical identities and fresh final measurements."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import socket
import struct
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,expected,name):
    require(sha(path)==expected,'managed_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def scalar(node,name):
    data=node['parameters'][name]['data']
    if data['type']=='binary64':return struct.unpack('>d',bytes.fromhex(data['value']))[0]
    require(data['type']=='signed_integer','managed_analysis_parameter_type');return int(data['value'])

def protected_tree(identity):
    model=copy.deepcopy(identity['model']);node=next(n for n in model['nodes'] if n['path']=='$.First.Delay1')
    del node['parameters']['DelayTime'];return model

def protected_receiver(identity,mode):
    model=copy.deepcopy(identity['model']);prefix='$.Dendrite1_1'
    def owned(path):return bool(re.fullmatch(re.escape(prefix)+r'\.ExcSynapse[1-9][0-9]*',path))
    if mode=='synapse_count':
        model['nodes']=[node for node in model['nodes'] if not owned(node['path'])]
        node=next(n for n in model['nodes'] if n['path']==prefix);del node['parameters']['NumExcitatorySynapses']
        node['child_order']=[name for name in node['child_order'] if not owned(prefix+'.'+name)]
        model['bindings']=[b for b in model['bindings'] if not
            ((b['target'].endswith(':Input') and owned(b['target'][:-6]) and b['kind']=='stimulus_port' and b['source']=='axon_first') or
             (b['source'].endswith(':Output') and owned(b['source'][:-7]) and b['target']==prefix+'.ExcChannel:SynapticInputs'))]
        for cache in model['caches']:
            if owned(cache['path']):require(cache=={'path':cache['path'],'cached_channels':[],'cached_membranes':[]},'managed_unsupported_synapse_cache')
        model['caches']=[cache for cache in model['caches'] if not owned(cache['path'])]
    else:del next(n for n in model['nodes'] if n['path']==prefix+'.ExcSynapse1')['parameters']['Resistance']
    return model

def audit_attempt(folder,output,auditor,canonical,fixture_name=None):
    # A caller may name the already declared engineering recipe when the same
    # fixture continues into an independently recorded passive-readout phase.
    report=read(folder/'attempt.json');name=folder.name if fixture_name is None else fixture_name
    require(report['kind']=='axone_managed_training_attempt' and report['schema_version']==1 and
            report['state'] in ('Exact','OutsideTolerance','BudgetExhausted') and report['classification_evaluated'] is False and
            report['portable_training_proof'] is False,'managed_attempt_not_a_closed_engineering_search')
    budget=4 if name in ('MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing',
        'AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation') else 16 if name=='ResistanceSearchRetainsOneSynapseAndFixedReference' else 32
    mode='tip_resistance' if budget==16 else 'synapse_count'
    require(report['maximum_presentations']==budget and report['normalization']==mode,'managed_attempt_declared_limits_changed')
    protocol=report['verification_protocol']
    require(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and
        protocol['wave_assignment']=='ordered_whole_burst' and protocol['peak_selection']=='assigned_burst_wave' and
        protocol['inputs']==[{'id':'axon_first','stimulus_id':'pulse0'},{'id':'axon_last','stimulus_id':'pulse1'}] and
        protocol['stimulus_ids']==['pulse0','pulse1'] and protocol['origin_stimulus_id']=='pulse0' and
        protocol['pattern_hash']==canonical([.01,.08]),'managed_declared_complete_packet_protocol_changed')
    files=sorted(folder.glob('probe*.csv'),key=lambda p:int(p.stem[5:]));count=len(files)
    require([p.stem for p in files]==['probe'+str(i) for i in range(count)] and
            report['requested_presentations']==report['actual_presentations']==report['completed_observations']==count<=budget,
            'managed_primary_presentations_or_budget_mismatch')
    presentations=[entry for entry in report['journal'] if entry['kind']=='presentation']
    require(len(presentations)==count>=4,'managed_presentation_journal_incomplete')
    captures=[];seen=set();tree=None;receiver=None;source=None;synapse_template=None
    for index,(primary,event) in enumerate(zip(files,presentations)):
        value=read(primary.with_suffix('.json'));packet=value['evidence'];observation=packet['observation'];prepared=packet['prepared']
        require(value['kind']=='axone_managed_native_probe' and value['capture_complete'] is True and value['packet_preserved'] is True,
                'managed_physical_packet_not_complete')
        identity=value['identity'];revision=canonical(identity)
        require(prepared['base_model_revision']==prepared['effective_model_revision']==revision==event['model_revision'],
                'managed_primary_identity_disagrees_with_journal')
        require(prepared['input_id']==protocol['inputs'][event['input_index']]['id'] and
            prepared['protocol_revision']==protocol['revision'] and observation['specification']['pattern_hash']==protocol['pattern_hash'],
            'managed_primary_protocol_context_disagrees')
        for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            physical=value[key];require(physical['valid'] is True and physical['diagnostics']==[] and
                canonical(physical['model'])==physical['sha256']==identity[digest],'managed_full_typed_identity_mismatch')
        physical_tree=value['tree_model_identity'];physical_receiver=value['receiver_model_identity']
        actual_tree=protected_tree(physical_tree);actual_receiver=protected_receiver(physical_receiver,mode)
        if index==0:tree=actual_tree;receiver=actual_receiver;source=identity['source']
        require(actual_tree==tree and actual_receiver==receiver and identity['source']==source,'managed_unowned_physics_or_source_changed')
        nodes={node['path']:node for node in physical_receiver['model']['nodes']}
        bank=nodes['$.Dendrite1_1'];ns=scalar(bank,'NumExcitatorySynapses')
        if index==0:
            synapse_template=copy.deepcopy(nodes['$.Dendrite1_1.ExcSynapse1']);del synapse_template['path']
            tree_nodes={n['path']:n for n in physical_tree['model']['nodes']}
            expected_first=.082 if name=='AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation' else .002
            require(scalar(tree_nodes['$.First.Delay1'],'DelayTime')==expected_first and
                scalar(tree_nodes['$.Last.Delay1'],'DelayTime')==.002 and ns==1 and
                scalar(nodes['$.Dendrite2_1'],'NumExcitatorySynapses')==1 and
                scalar(nodes['$.Dendrite2_1.ExcSynapse1'],'Resistance')==86e6,'managed_initial_physical_fixture_differs')
        require(1<=ns<=128 and (mode!='tip_resistance' or ns==1),'managed_normalization_count_outside_domain')
        for number in range(1,ns+1):
            synapse=nodes[f'$.Dendrite1_1.ExcSynapse{number}'];resistance=scalar(synapse,'Resistance')
            require(8.6e6<=resistance<=860e6,'managed_resistance_outside_domain')
            if mode=='synapse_count':require(resistance==86e6,'managed_ns_search_changed_resistance')
            if mode=='synapse_count':
                actual=copy.deepcopy(synapse);del actual['path'];require(actual==synapse_template,'managed_new_synapse_physics_changed')
        admission=value['integration_admission'];require(admission['valid'] is True and admission['channels'] and
            all(math.isfinite(c['maximum_step_gain']) and 0<=c['maximum_step_gain']<2 for c in admission['channels']),
            'managed_physical_integration_not_admitted')
        projection=output/f'{name}-projection{index}.csv';samples=[]
        with primary.open(encoding='utf-8',newline='') as stream,projection.open('x',encoding='utf-8',newline='') as target:
            reader=csv.DictReader(stream);require(reader.fieldnames==['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],
                'managed_primary_columns_changed')
            writer=csv.writer(target);writer.writerow(['time','stimulus','soma0','soma1'])
            for row in reader:
                require(int(row['tick'])==len(samples) and all(math.isfinite(float(v)) for v in row.values()) and
                    abs(float(row['time'])-len(samples)/2000)<=1e-12,'managed_primary_clock_or_numeric_failure')
                writer.writerow([row[key] for key in ('time','source','soma1','soma2')]);samples.append(row)
        require(len(samples)==601,'managed_primary_window_incomplete')
        fronts={}
        for column in ('source','path1','path2'):
            ticks=[];high=False
            for tick,row in enumerate(samples):
                level=float(row[column]);require(level in (0.,1.),'managed_nonbinary_axonal_signal')
                if level>.5 and not high:ticks.append(tick)
                high=level>.5
            require(len(ticks)==2 and not high,'managed_packet_loss_extra_or_censoring');fronts[column]=ticks
        require(fronts['source']==[20,180] and all(a>=b for column in ('path1','path2') for a,b in zip(fronts[column],fronts['source'])),
                'managed_packet_source_or_order_mismatch')
        audit=auditor.audit_axone_probe(packet,projection);require(audit['valid_observation'] and audit['trace_checked'],'managed_shared_wave_audit_failed')
        spec=observation['specification'];key=(spec['run_id'],spec['trial_id']);require(key not in seen,'managed_reused_physical_trial');seen.add(key)
        require(key==(event['run_id'],event['trial_id']) and prepared['model_epoch']==event['epoch'],'managed_trial_or_epoch_disagrees')
        peak=observation['peaks'][event['input_index']];origin=observation['stimuli'][0]['time']
        require(event['raw_potential']==peak['raw_potential'] and abs(event['arrival']-(peak['time']-origin))<=1e-12 and
            abs(event['plateau_end']-(peak['plateau_end']-origin))<=1e-12,'managed_journal_measurement_not_primary_derived')
        tree_nodes={n['path']:n for n in physical_tree['model']['nodes']}
        parameters={'delay_ticks':math.floor(scalar(tree_nodes['$.First.Delay1'],'DelayTime')*2000),
                    'synapses':ns,'resistance':scalar(nodes['$.Dendrite1_1.ExcSynapse1'],'Resistance')}
        captures.append({'event':event,'packet':packet,'parameters':parameters,
                         'primary_sha256':sha(primary),'metadata_sha256':sha(primary.with_suffix('.json'))})
    references=captures[:2];require([v['event']['purpose'] for v in references]==['CapturingReferences']*2 and
        [v['event']['input_index'] for v in references]==[0,1] and len({v['event']['model_revision'] for v in references})==1,
        'managed_initial_references_not_fresh_complete_set')
    certificate=report['final_certificate'];require(certificate['model_revision']==report['current_model_revision'] and
        certificate['model_epoch']==report['model_epoch'] and certificate['reference_model_revision']==references[0]['event']['model_revision'] and
        certificate['reference_model_epoch']==0 and len(certificate['residuals'])==2,'managed_final_certificate_context')
    finals=captures[-2:];require(all(v['event']['purpose']=='FinalVerification' for v in finals) and
        len({v['event']['run_id'] for v in finals})==1 and {v['event']['input_index'] for v in finals}=={0,1} and
        all(v['event']['model_revision']==certificate['model_revision'] for v in finals),'managed_final_pass_is_not_fresh_all_input_set')
    selected={v['event']['input_index']:v for v in finals}
    peaks={i:v['packet']['observation']['peaks'][i] for i,v in selected.items()}
    def relative_peak(capture,index):
        observation=capture['packet']['observation'];peak=observation['peaks'][index];origin=observation['stimuli'][0]['time']
        return peak['raw_potential'],peak['time']-origin,peak['plateau_end']-origin
    anchor=relative_peak(selected[1],1)
    absolute=0. if mode=='tip_resistance' else .001;sync=.0001 if name=='MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing' else .001
    exact=True
    for index,residual in enumerate(certificate['residuals']):
        peak=peaks[index];target=references[index]['packet']['observation']['peaks'][index]['raw_potential']
        amplitude=peak['raw_potential']-target
        current=relative_peak(selected[index],index)
        low=current[1]-anchor[2] if index==0 else 0.
        high=current[2]-anchor[1] if index==0 else 0.
        require(residual['trial_id']==selected[index]['event']['trial_id'] and residual['input_id']==peak['input_id'] and
            residual['target_raw_potential']==target and residual['measured_raw_potential']==peak['raw_potential'] and
            residual['amplitude_residual']==amplitude and residual['amplitude_tolerance']==absolute and
            abs(residual['timing_low']-low)<=1e-12 and abs(residual['timing_high']-high)<=1e-12,'managed_certificate_residual_not_primary_derived')
        within_amplitude=abs(amplitude)<=absolute;within_time=max(abs(low),abs(high))<=sync
        require(residual['within_amplitude']==within_amplitude and residual['within_timing']==within_time,'managed_certificate_tolerance_flags')
        exact=exact and within_amplitude and within_time
    require(certificate['exact']==exact==report['training_complete'] and (report['state']=='Exact')==exact,'managed_false_training_claim')
    if name=='MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing':require(not exact and count==4 and report['state']=='BudgetExhausted','managed_minimum_budget_control')
    if name=='AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation':require(exact and count==4,'managed_already_aligned_control')
    position=-1;preceding=None
    for entry in report['journal']:
        if entry['kind']=='presentation':position+=1;continue
        require(entry['kind']=='candidate_measurement' and 1<=position<count-1,'managed_unlocated_candidate_event')
        before=captures[position];after=captures[position+1];anchor_capture=captures[position-1]
        before_event=before['event'];after_event=after['event'];i=entry['input_index']
        require(before_event['purpose']=='MeasuringInput' and before_event['input_index']==i==0 and
            anchor_capture['event']['purpose']=='MeasuringAnchor' and anchor_capture['event']['input_index']==1 and
            before_event['model_revision']==anchor_capture['event']['model_revision']==entry['model_revision'] and
            before_event['epoch']==anchor_capture['event']['epoch']==entry['epoch'],'managed_candidate_has_no_same_revision_anchor')
        measured=relative_peak(before,i);target=references[i]['packet']['observation']['peaks'][i]['raw_potential']
        measured_anchor=relative_peak(anchor_capture,1);low=measured[1]-measured_anchor[2];high=measured[2]-measured_anchor[1]
        require(entry['raw_potential']==measured[0] and entry['target_raw_potential']==target and
            entry['amplitude_residual']==measured[0]-target and abs(entry['timing_residual_low']-low)<=1e-12 and
            abs(entry['timing_residual_high']-high)<=1e-12 and entry['within_timing']==(max(abs(low),abs(high))<=sync) and
            entry['within_amplitude']==(abs(measured[0]-target)<=absolute),'managed_candidate_not_measured_against_own_target')
        require(entry['resulting_revision']==after_event['model_revision'],'managed_candidate_result_revision_not_observed')
        changed=entry['parameter_changed'];require(type(changed) is bool,'managed_candidate_change_flag_not_boolean')
        require(after_event['epoch']==before_event['epoch']+int(changed) and
            (before_event['model_revision']!=after_event['model_revision'])==changed,'managed_candidate_edit_epoch_or_hash_mismatch')
        expected=copy.deepcopy(before['parameters'])
        if changed:
            if 'delay_ticks' in entry:expected['delay_ticks']=entry['delay_ticks']
            else:expected.update(synapses=entry['synapses'],resistance=entry['resistance'])
        require(after['parameters']==expected,'managed_actual_parameters_do_not_match_declared_edit')
        preceding=position
    require(position==count-1,'managed_journal_presentation_inventory_changed')
    edits=[event for event in report['journal'] if event['kind']=='candidate_measurement' and event['parameter_changed']]
    return {'case':name,'state':report['state'],'exact':exact,'presentations':count,'budget':budget,
            'delay_edits':sum('delay_ticks' in e for e in edits),'normalization_edits':sum('synapses' in e for e in edits),
            'primary_wave_and_full_physical_identity_audit':True,'fresh_final_residuals_independently_derived':True,
            'report_sha256':sha(folder/'attempt.json'),'primary_records':[{k:v for k,v in row.items() if k.endswith('sha256')} for row in captures]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_managed_archive');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_managed_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_managed_training_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'model_executed':False,'full_P2_accepted':False,'producer_sha256':sha(Path(__file__))}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status'];require(status['role']=='native' and status['native_checks_passed'] is True and
            status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed' and
            status['process_evidence']['runtime_provenance']=='loaded_files_captured' and status['process_evidence']['cooperative_capture']=='completed',
            'full_passed_captured_managed_gate_required')
        gate=data/pointer['attempt_relative'];protocol=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json');verdict=read(gate/'result.json')
        require(protocol['kind']=='axone_managed_training_contract' and verdict['expected_cases']==34,'full_managed_contract_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'managed_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'axon_managed_primary_auditor')
        directory=gate/'native-gate/native/AxoneManagedTraining'
        names=['CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification','MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing',
               'AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation','ResistanceSearchRetainsOneSynapseAndFixedReference']
        rows=[audit_attempt(directory/name,output,auditor,canonical_model_sha256) for name in names]
        invalid=read(directory/'PatternMutationStopsPhysicalObservationAndCannotCreateCertificate/attempt.json')
        require(invalid['state']=='InvalidObservation' and invalid['training_complete'] is False,'managed_mutation_was_not_rejected')
        result.update(analysis_complete=True,rows=rows,input_manifest_sha256=pointer['manifest']['sha256'],
            normalization_edit_count=sum(row['normalization_edits'] for row in rows),
            scope='Four complete engineering attempts, raw waves, complete typed physical identities and independent final residuals. Three boundary/lease cases and post-certificate mutation are native assertion checks. No classification, portable learned state, local learning or full P2 acceptance.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'cases':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
