"""Independent primary-data audit for explicitly bounded main AX training.

Derived from CanonicalTraining without changing the accepted historical reader.
The old pilot is a regression fixture with its own declared 1% tolerance;
main v2 uses absolute 1e-5, both normalizers, and at most 12575 delay ticks.
No neuron model is executed by this module.
"""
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
    require(sha(path)==expected,'pilot_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def scalar(node,name):
    require(node['parameters'][name]['binding'] is False,'main_bound_physical_parameter')
    data=node['parameters'][name]['data']
    if data['type']=='binary64':return struct.unpack('>d',bytes.fromhex(data['value']))[0]
    if data['type']=='boolean':
        require(type(data['value']) is bool,'pilot_boolean_parameter_type');return data['value']
    require(data['type']=='signed_integer','pilot_parameter_type');return int(data['value'])

def protected_tree(identity):
    model=copy.deepcopy(identity['model'])
    for i in range(1,4):del next(n for n in model['nodes'] if n['path']==f'$.Leaf{i}.Delay1')['parameters']['DelayTime']
    return model

def protected_receiver(identity,normalization):
    model=copy.deepcopy(identity['model'])
    if normalization=='tip_resistance':
        for i in range(1,4):
            node=next(n for n in model['nodes'] if n['path']==f'$.Dendrite{i}_1.ExcSynapse1')
            del node['parameters']['Resistance']
        return model
    require(normalization=='synapse_count','main_unknown_normalizer')
    for i in range(1,4):
        prefix=f'$.Dendrite{i}_1'
        def owned(path):return re.fullmatch(re.escape(prefix)+r'\.ExcSynapse[1-9][0-9]*',path) is not None
        model['nodes']=[node for node in model['nodes'] if not owned(node['path'])]
        node=next(n for n in model['nodes'] if n['path']==prefix);del node['parameters']['NumExcitatorySynapses']
        node['child_order']=[name for name in node['child_order'] if not owned(prefix+'.'+name)]
        model['bindings']=[b for b in model['bindings'] if not
            ((b['target'].endswith(':Input') and owned(b['target'][:-6]) and b['kind']=='stimulus_port' and b['source']==f'axon_p{i}') or
             (b['source'].endswith(':Output') and owned(b['source'][:-7]) and b['target']==prefix+'.ExcChannel:SynapticInputs'))]
        for cache in model['caches']:
            if owned(cache['path']):require(cache=={'path':cache['path'],'cached_channels':[],'cached_membranes':[]},'pilot_unsupported_synapse_cache')
        model['caches']=[cache for cache in model['caches'] if not owned(cache['path'])]
    return model

def fronts(rows,key):
    starts=[];ends=[];high=False
    for index,row in enumerate(rows):
        value=float(row[key]);require(value in (0.,1.),'pilot_nonbinary_signal')
        current=value>.5
        if current and not high:starts.append(index)
        if high and not current:ends.append(index)
        high=current
    require(not high and len(starts)==len(ends),'pilot_censored_event')
    return starts,ends

def wave_diagnostics(rows,observation,auditor):
    """Recompute all measured positive maxima even when strict assignment fails."""
    spec=observation['specification'];minimum=spec['minimum_amplitude'];diagnostics=[]
    require(len(spec['baseline'])==4 and len(observation['burst_assignments'])==4,'pilot_wave_dimensions')
    times=[float(row['time']) for row in rows]
    for channel,assignment in enumerate(observation['burst_assignments']):
        require(assignment['channel']==channel,'pilot_wave_channel_order')
        raw=[float(row[f'soma{channel+1}']) for row in rows];signal=[v-spec['baseline'][channel] for v in raw]
        maxima=auditor.measured_wave_plateaus(signal,minimum)
        clipped=(signal[0]>=minimum and signal[0]>=signal[1]) or (signal[-1]>=minimum and signal[-1]>=signal[-2])
        validity='clipped' if clipped else 'missing' if len(maxima)<4 else 'ambiguous' if len(maxima)>4 else 'valid'
        if validity=='valid' and any(auditor.after(event['time'],times[peak[0]]) for event,peak in zip(observation['stimuli'],maxima)):validity='ambiguous'
        require(assignment['validity']==validity and len(assignment['waves'])==len(maxima),'pilot_assignment_not_primary_derived')
        for wave,(first,last) in zip(assignment['waves'],maxima):
            require(auditor.equal(wave['time'],times[first]) and auditor.equal(wave['plateau_end'],times[last]) and
                    wave['raw_potential']==raw[first]==raw[last] and auditor.equal(wave['amplitude'],signal[first]),'pilot_wave_not_measured_maximum')
        diagnostics.append({'channel':channel,'positive_maxima':len(maxima),'validity':validity,
                            'times_s':[times[first] for first,_ in maxima],'boundary_clipped':clipped})
    return diagnostics

def validate_domain(case):
    require(case['scope'] in ('main_axone_v2','accepted_canonical_regression'),'main_unknown_audit_scope')
    absolute,relative_tolerance,sync=case['tolerances']
    maximum_presentations=case['maximum_presentations'];maximum_synapses=case['maximum_synapses']
    maximum_delay=case['maximum_delay_ticks'];normalization=case['normalization']
    minimum_r=case['minimum_resistance'];maximum_r=case['maximum_resistance']
    initial_ticks=case['initial_delay_ticks'];initial_seconds=case['initial_delay_seconds']
    require(normalization in ('synapse_count','tip_resistance') and type(maximum_presentations) is int and
            8<=maximum_presentations<=2048 and type(maximum_synapses) is int and
            maximum_synapses==(128 if normalization=='synapse_count' else 1) and
            ((minimum_r,maximum_r)==((86e6,86e6) if normalization=='synapse_count' else (8.6e6,860e6)) or
             (case['scope']=='accepted_canonical_regression' and normalization=='synapse_count' and (minimum_r,maximum_r)==(8.6e6,860e6))) and
            type(maximum_delay) is int and maximum_delay in (12000,12575) and
            case['frequency_hz']==20000 and case['receiver']['channel_capacity_f'] in (25e-12,1e-9) and
            len(initial_ticks)==len(initial_seconds)==len(case['source_isi_s'])==4 and
            all(type(v) is int and 1<=v<=maximum_delay for v in initial_ticks) and
            all(math.isfinite(s) and math.floor(s*20000)==t for s,t in zip(initial_seconds,initial_ticks)) and
            initial_ticks[-1]==40 and initial_seconds[-1]==.002 and
            all(math.isfinite(v) and v>0 for v in case['source_isi_s']) and
            all(math.isfinite(v) and v>=0 for v in case['tolerances']), 'main_invalid_explicit_domain')
    if case['scope']=='main_axone_v2':
        require(maximum_delay==12575 and maximum_presentations in (128,512,2048) and
                absolute==1e-5 and relative_tolerance==0. and
                sync==({25e-12:.0001,1e-9:.001223388540446074}[case['receiver']['channel_capacity_f']]),
                'main_domain_does_not_match_preregistered_matrix')
    else:
        require(maximum_delay==12000 and maximum_presentations==128 and normalization=='synapse_count' and
                case['receiver']['channel_capacity_f']==25e-12 and case['tolerances']==[0.,.01,.0001],
                'main_regression_domain_changed')
    return case


def audit_case(folder,case,output,auditor,canonical):
    validate_domain(case)
    absolute,relative_tolerance,sync=case['tolerances']
    maximum_presentations=case['maximum_presentations'];maximum_synapses=case['maximum_synapses']
    maximum_delay=case['maximum_delay_ticks'];normalization=case['normalization']
    initial_ticks=case['initial_delay_ticks'];initial_seconds=case['initial_delay_seconds']
    report=read(folder/'attempt.json');protocol=report['verification_protocol'];frequency=case['frequency_hz'];M=4
    isi=case['source_isi_s']
    require(report['kind']=='axone_managed_training_attempt' and report['schema_version']==1 and report['run_id']==case['id'] and
            report['source_isi_s']==isi and report['maximum_presentations']==maximum_presentations and report['maximum_delay_ticks']==maximum_delay and
            report['window_end_tick']==30000 and report['normalization']==normalization and report['maximum_synapses']==maximum_synapses and
            report['minimum_resistance']==case['minimum_resistance'] and report['maximum_resistance']==case['maximum_resistance'],
            'main_declared_configuration_changed')
    require(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and
            protocol['wave_assignment']=='ordered_whole_burst' and protocol['peak_selection']=='assigned_burst_wave' and
            protocol['inputs']==[{'id':f'axon_p{i+1}','stimulus_id':f'pulse{i}'} for i in range(M)] and
            protocol['stimulus_ids']==[f'pulse{i}' for i in range(M)] and protocol['origin_stimulus_id']=='pulse0' and
            protocol['pattern_hash']==canonical(isi),'pilot_protocol_changed')
    require(report['classification_evaluated'] is False and report['portable_training_proof'] is False,'pilot_unsupported_final_claim')
    files=sorted(folder.glob('probe*.csv'),key=lambda p:int(p.stem[5:]));N=len(files)
    require(1<=N<=maximum_presentations and [p.stem for p in files]==['probe'+str(i) for i in range(N)] and
            report['requested_presentations']==report['actual_presentations']==report['saved_trials']==N,'pilot_primary_presentation_count')
    presentations=[e for e in report['journal'] if e['kind']=='presentation'];captures=[];seen=set();baseline=None;templates={}
    for index,primary in enumerate(files):
        value=read(primary.with_suffix('.json'));packet=value['evidence'];observation=packet['observation'];prepared=packet['prepared'];identity=value['identity']
        require(value['kind']=='axone_managed_native_probe' and value['capture_complete'] is True and
                observation['complete'] is True and observation['sample_count']==30001,'pilot_incomplete_capture')
        profile=observation['specification']['stimulus_profile']
        require(profile=={'generator_class':'NPulseGeneratorTransit','amplitude':1.,'pulse_length':.001,
                'frequency_hz':20000.,'frequency_deviation':0.,'use_transit_signal':False,'use_pattern_output':False},
                'main_unexpected_source_profile')
        require(prepared['routing']=='axone_full_burst' and prepared['base_model_revision']==prepared['effective_model_revision']==canonical(identity) and
                packet['current_base_revision']==canonical(identity),'pilot_combined_model_identity_mismatch')
        for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            typed=value[key];require(typed['valid'] is True and typed['diagnostics']==[] and canonical(typed['model'])==typed['sha256']==identity[digest],
                                     'pilot_full_typed_identity_mismatch')
        protected=(protected_tree(value['tree_model_identity']),protected_receiver(value['receiver_model_identity'],normalization),identity['source'],identity['root_order'],identity['paths'])
        if baseline is None:baseline=protected
        require(protected==baseline and identity['frequency_hz']==frequency,'pilot_unowned_physics_or_source_changed')
        require(identity['root_order']==['DatasetMatrix','Axon','Neuron','Trainer'] and
                identity['paths']==[{'id':f'axon_p{i}','port':f'p{i}','bank':f'Dendrite{i}_1','soma':f'Soma{i}'} for i in range(1,5)],
                'pilot_declared_order_or_paths_changed')
        tn={n['path']:n for n in value['tree_model_identity']['model']['nodes']};rn={n['path']:n for n in value['receiver_model_identity']['model']['nodes']}
        delays={p for p in tn if re.fullmatch(r'\$\.(Stem|Leaf[1-4])\.Delay[0-9]+',p)}
        require({f'$.Leaf{i}.Delay1' for i in range(1,5)}<=delays,'main_private_delay_missing')
        for key in delays-{f'$.Leaf{i}.Delay1' for i in range(1,5)}:
            require(scalar(tn[key],'DelayTime')==.002,'main_fixed_internode_delay_changed')
        require(scalar(rn['$.LTZone'],'Threshold')==1. and
                {p for p in rn if re.fullmatch(r'\$\.Dendrite[0-9]+_[0-9]+',p)}=={f'$.Dendrite{i}_1' for i in range(1,5)},
                'pilot_receiver_threshold_or_short_structure_changed')
        parameters=[]
        for i in range(1,M+1):
            bank=f'$.Dendrite{i}_1';ns=scalar(rn[bank],'NumExcitatorySynapses');require(1<=ns<=maximum_synapses,'pilot_synapse_count_domain')
            require({p for p in rn if re.fullmatch(re.escape(bank)+r'\.ExcSynapse[1-9][0-9]*',p)}==
                    {bank+f'.ExcSynapse{k}' for k in range(1,ns+1)},'main_bank_nodes_disagree_with_synapse_count')
            delay=scalar(tn[f'$.Leaf{i}.Delay1'],'DelayTime');require(math.isfinite(delay) and 0<=math.floor(delay*frequency)<=maximum_delay,'pilot_delay_domain')
            if index==0:
                templates[i]=copy.deepcopy(rn[bank+'.ExcSynapse1']);del templates[i]['path']
                if normalization=='tip_resistance':del templates[i]['parameters']['Resistance']
                require(ns==1 and delay==initial_seconds[i-1] and math.floor(delay*frequency)==initial_ticks[i-1],
                        'pilot_initial_parameters_changed')
            resistance=scalar(rn[bank+'.ExcSynapse1'],'Resistance')
            require(math.isfinite(resistance) and case['minimum_resistance']<=resistance<=case['maximum_resistance'] and
                    (normalization!='synapse_count' or resistance==86e6) and
                    (index!=0 or resistance==86e6),'main_resistance_outside_declared_domain')
            for k in range(1,ns+1):
                synapse=copy.deepcopy(rn[bank+f'.ExcSynapse{k}']);del synapse['path']
                if normalization=='tip_resistance':del synapse['parameters']['Resistance']
                require(synapse==templates[i] and scalar(rn[bank+f'.ExcSynapse{k}'],'Resistance')==resistance,'pilot_synapse_physics_changed')
            parameters.append({'delay_ticks':math.floor(delay*frequency),'synapses':ns,'resistance':resistance})
            for membrane in (f'$.Soma{i}',bank):
                require(scalar(rn[membrane+'.ExcChannel'],'Capacity')==case['receiver']['channel_capacity_f'] and
                        scalar(rn[membrane+'.InhChannel'],'Capacity')==case['receiver']['channel_capacity_f'] and
                        scalar(rn[membrane],'FeedbackGain')==2.,'pilot_receiver_capacity_or_feedback_changed')
        require(parameters[-1]=={'delay_ticks':40,'synapses':1,'resistance':86e6},'pilot_fixed_reference_changed')
        for section,count in [('Stem',1),*((f'Leaf{i}',3) for i in range(1,5))]:
            for node in range(1,count+1):
                prefix=f'$.{section}.Segment{node}';zone=tn[prefix+'.LTZone']
                require(scalar(tn[prefix+'.Soma.ExcChannel'],'Capacity')==25e-12 and scalar(tn[prefix+'.Soma.InhChannel'],'Capacity')==25e-12 and
                        scalar(zone,'TimeConstant')==.00144 and scalar(zone,'Threshold')==.02 and scalar(zone,'ThresholdOff')==0. and
                        scalar(zone,'PulseAmplitude')==1. and scalar(zone,'UseLTZIntegtation') is True and
                        scalar(zone,'UseSpikeStabilizer') is True,'pilot_axon_node_profile_changed')
        admission=value['integration_admission'];require(admission['valid'] is True,'pilot_integration_not_admitted')
        projection=output/(case['id']+'_'+primary.name)
        with primary.open(encoding='utf-8',newline='') as stream:reader=csv.DictReader(stream);rows=list(reader)
        require(reader.fieldnames==['tick','time','source',*[f'path{i}' for i in range(1,5)],*[f'soma{i}' for i in range(1,5)],'lt_input','neuron_output'] and
                len(rows)==30001,'pilot_primary_schema_or_window')
        for tick,row in enumerate(rows):
            require(int(row['tick'])==tick and all(math.isfinite(float(v)) for v in row.values()) and abs(float(row['time'])-tick/frequency)<=1e-12,
                    'pilot_primary_numeric_or_clock_failure')
        with projection.open('x',encoding='utf-8',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['time','stimulus',*[f'soma{i}' for i in range(4)]])
            for row in rows:writer.writerow([row[key] for key in ('time','source','soma1','soma2','soma3','soma4')])
        starts,ends=fronts(rows,'source');require(len(starts)==4 and starts[0]>0,'pilot_source_event_count')
        require(starts==case['expected_source_ticks'],'main_source_ticks_not_declared_target')
        require(all(abs((end-start)/frequency-.001)<=2/frequency for start,end in zip(starts,ends)),'pilot_source_width')
        previous=0
        for tick,gap in zip(starts,isi):require(abs((tick-previous)/frequency-gap)<=2/frequency,'pilot_source_isi_mismatch');previous=tick
        require([e['id'] for e in observation['stimuli']]==protocol['stimulus_ids'] and
                all(abs(e['time']-tick/frequency)<=1e-12 for e,tick in zip(observation['stimuli'],starts)),'pilot_source_not_actual_events')
        terminal_counts=[];preserved=True
        for i in range(1,5):
            terminal,_=fronts(rows,f'path{i}');terminal_counts.append(len(terminal))
            preserved=preserved and len(terminal)==4 and all(t>=s for t,s in zip(terminal,starts))
        require(type(value['packet_preserved']) is bool and value['packet_preserved']==preserved,'pilot_packet_preservation_claim')
        diagnostics=wave_diagnostics(rows,observation,auditor)
        valid=preserved and all(d['validity']=='valid' for d in diagnostics)
        require(observation['valid']==valid,'pilot_observation_validity_not_primary_derived')
        strict=auditor.audit_axone_probe(packet,projection)
        require(strict['valid_observation']==valid and (not valid or strict['trace_checked']),'pilot_strict_wave_audit')
        selected=next(i for i,p in enumerate(protocol['inputs']) if p['id']==prepared['input_id'])
        trial=(observation['specification']['run_id'],observation['specification']['trial_id']);require(trial not in seen,'pilot_repeated_trial');seen.add(trial)
        capture={'value':value,'packet':packet,'observation':observation,'prepared':prepared,'revision':canonical(identity),'parameters':parameters,
                 'valid':valid,'purpose':value['purpose'],'input':selected,'trial':trial,'primary_sha256':sha(primary),'metadata_sha256':sha(primary.with_suffix('.json')),
                 'terminal_counts':terminal_counts,'wave_diagnostics':diagnostics}
        if valid:
            event=presentations[len(captures)]
            require((event['run_id'],event['trial_id'])==trial and event['purpose']==value['purpose'] and event['input_index']==selected and
                    event['epoch']==prepared['model_epoch'] and event['model_revision']==capture['revision'],'pilot_presentation_journal_context')
            peak=observation['peaks'][selected];origin=observation['stimuli'][0]['time']
            require(event['raw_potential']==peak['raw_potential'] and abs(event['arrival']-(peak['time']-origin))<=1e-12 and
                    abs(event['plateau_end']-(peak['plateau_end']-origin))<=1e-12,'pilot_journal_not_primary_measured')
        else:
            require(index==N-1 and report['physical_negative_observation'] is True and report['state']=='InvalidObservation' and
                    not report['training_complete'],'pilot_invalid_probe_not_terminal_negative')
        captures.append(capture)
    completed=sum(c['valid'] for c in captures)
    require(report['completed_observations']==completed==len(presentations),'pilot_completed_count_mismatch')
    if completed>=4:
        require(all(c['purpose']=='CapturingReferences' and c['input']==i and c['prepared']['model_epoch']==0 for i,c in enumerate(captures[:4])),
                'pilot_initial_reference_set_not_separate')
    position=-1;edits=[];transitions=set()
    def relative(capture,index):
        p=capture['observation']['peaks'][index];origin=capture['observation']['stimuli'][0]['time']
        return p['raw_potential'],p['time']-origin,p['plateau_end']-origin
    for entry in report['journal']:
        if entry['kind']=='presentation':position+=1;continue
        require(entry['kind']=='candidate_measurement' and completed>=4 and 1<=position<N-1,'pilot_unlocated_candidate')
        require(position not in transitions,'pilot_repeated_candidate_transition');transitions.add(position)
        before,after,anchor=captures[position],captures[position+1],captures[position-1];i=entry['input_index']
        require(0<=i<3 and before['purpose']=='MeasuringInput' and before['input']==i and anchor['purpose']=='MeasuringAnchor' and anchor['input']==3 and
                before['revision']==anchor['revision']==entry['model_revision'] and before['prepared']['model_epoch']==anchor['prepared']['model_epoch']==entry['epoch'],
                'pilot_candidate_without_fresh_same_revision_anchor')
        measured=relative(before,i);fixed=relative(anchor,3);target=relative(captures[i],i)[0];low=measured[1]-fixed[2];high=measured[2]-fixed[1]
        require(entry['raw_potential']==measured[0] and entry['target_raw_potential']==target and entry['amplitude_residual']==measured[0]-target and
                abs(entry['timing_residual_low']-low)<=1e-12 and abs(entry['timing_residual_high']-high)<=1e-12 and
                entry['within_timing']==(max(abs(low),abs(high))<=sync) and entry['within_amplitude']==(abs(measured[0]-target)<=absolute+relative_tolerance*abs(target)),
                'pilot_candidate_residuals_not_measured')
        changed=entry['parameter_changed'];require(type(changed) is bool,'pilot_candidate_changed_type')
        expected=copy.deepcopy(before['parameters'])
        if changed:
            if 'delay_ticks' in entry:expected[i]['delay_ticks']=entry['delay_ticks']
            else:expected[i].update(synapses=entry['synapses'],resistance=entry['resistance'])
            edits.append(entry)
        require(after['parameters']==expected and after['prepared']['model_epoch']==before['prepared']['model_epoch']+int(changed) and
                after['revision']==entry['resulting_revision'] and (after['revision']!=before['revision'])==changed,'pilot_actual_edit_disagrees_with_journal')
    for index,(before,after) in enumerate(zip(captures,captures[1:])):
        if index not in transitions:
            require(before['parameters']==after['parameters'] and before['revision']==after['revision'] and
                    before['prepared']['model_epoch']==after['prepared']['model_epoch'],'pilot_unjournaled_parameter_change')
    if report['state']!='InvalidObservation':
        require(report['state'] in ('Exact','OutsideTolerance','BudgetExhausted') and completed==N and N>=8 and report['physical_negative_observation'] is False,
                'pilot_search_not_closed')
        certificate=report['final_certificate'];finals=captures[-4:]
        require(all(c['purpose']=='FinalVerification' and c['input']==i for i,c in enumerate(finals)) and
                len({c['revision'] for c in finals})==1 and len({c['trial'][0] for c in finals})==1 and
                certificate['model_revision']==report['current_model_revision']==finals[0]['revision'] and
                certificate['model_epoch']==report['model_epoch']==finals[0]['prepared']['model_epoch'] and
                certificate['reference_model_revision']==captures[0]['revision'] and certificate['reference_model_epoch']==0 and len(certificate['residuals'])==4,
                'pilot_final_not_fresh_same_model_set')
        fixed=relative(finals[-1],3);exact=True
        for i,residual in enumerate(certificate['residuals']):
            measured=relative(finals[i],i);target=relative(captures[i],i)[0];low=measured[1]-fixed[2];high=measured[2]-fixed[1]
            amplitude=measured[0]-target;tolerance=absolute+relative_tolerance*abs(target);within_a=abs(amplitude)<=tolerance;within_t=max(abs(low),abs(high))<=sync;exact=exact and within_a and within_t
            require(residual['trial_id']==finals[i]['trial'][1] and residual['input_id']==f'axon_p{i+1}' and residual['target_raw_potential']==target and
                    residual['measured_raw_potential']==measured[0] and residual['amplitude_residual']==amplitude and residual['amplitude_tolerance']==tolerance and
                    abs(residual['timing_low']-low)<=1e-12 and abs(residual['timing_high']-high)<=1e-12 and residual['within_amplitude']==within_a and
                    residual['within_timing']==within_t,'pilot_final_residual_not_primary_derived')
        require(certificate['exact']==exact==report['training_complete'] and (report['state']=='Exact')==exact,'pilot_exact_claim_disagrees')
    else:require(not report['training_complete'],'pilot_negative_claims_trained')
    return {'case':case['id'],'state':report['state'],'presentations':N,'completed_observations':completed,'exact':report['training_complete'],
            'physical_negative_observation':report['physical_negative_observation'],'delay_edits':sum('delay_ticks' in e for e in edits),
            'normalization_edits':sum('synapses' in e or 'resistance' in e for e in edits),'report_sha256':sha(folder/'attempt.json'),
            'audit_scope':case['scope'],'normalization':normalization,'tolerances':case['tolerances'],
            'final_revision':captures[-1]['revision'],'final_tree':captures[-1]['value']['tree_model_identity'],
            'initial_receiver':captures[0]['value']['receiver_model_identity'],
            'final_receiver':captures[-1]['value']['receiver_model_identity'],'final_identity':captures[-1]['value']['identity'],
            'initial_parameters':captures[0]['parameters'],'final_parameters':captures[-1]['parameters'],
            'trials':[{k:c[k] for k in ('primary_sha256','metadata_sha256','terminal_counts','wave_diagnostics','valid','purpose','input')} for c in captures]}


def main_domain(config,condition,corpus):
    """Call only after the caller has checked all three LF source records."""
    require(config['kind']=='axone_main_training_configuration' and config['runtime_execution_allowed'] is True and
            condition['kind']=='axone_main_matrix_input_condition' and condition['method']=='axone' and
            condition['id']==config['id'] and condition['normalization'] in ('ns','rs') and
            config['source_input_fingerprint_sha256']==condition['input_fingerprint_sha256'] and
            config['corpus_record']==condition['corpus_record'] and corpus['kind']=='axone_main_input_corpus' and
            config['frequency_hz']==condition['frequency_hz']==corpus['frequency_hz']==20000 and
            config['end_tick']==30000 and corpus['M']==condition['M']==4,'main_condition_binding_changed')
    limits=config['limits'];training=condition['training'];tree=condition['axon_recipe']
    # Do not derive the old pilot's domain from a name, or reuse its 1%.
    case={'scope':'main_axone_v2','id':condition['id'],'frequency_hz':20000,
          'normalization':'synapse_count' if condition['normalization']=='ns' else 'tip_resistance',
          'maximum_presentations':limits['maximum_presentations'],'maximum_delay_ticks':limits['maximum_delay_ticks'],
          'maximum_synapses':limits['maximum_synapses'],'minimum_resistance':limits['minimum_resistance_ohm'],
          'maximum_resistance':limits['maximum_resistance_ohm'],
          'receiver':{'channel_capacity_f':condition['receiver_capacity_f']},
          'tolerances':[training['amplitude_absolute_tolerance'],training['amplitude_relative_tolerance'],training['synchronization_tolerance_s']],
          'initial_delay_ticks':tree['delay1_ticks'],'initial_delay_seconds':tree['delay1_seconds'],
          'source_isi_s':corpus['target']['isi_s'],'expected_source_ticks':corpus['target']['expected_source_ticks']}
    require(case['maximum_presentations']==training['maximum_actual_presentations'] and
            case['receiver']['channel_capacity_f']==config['receiver_reference']['capacity_f'] and
            case['tolerances'][2]==config['receiver_reference']['synchronization_tolerance_s'], 'main_bound_limits_differ_from_input')
    return validate_domain(case)


def audit_receiver_reference(value,result,canonical):
    from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,audit_identity
    require(value['kind']=='timelearner_model_archive' and value['dynamic_checkpoint'] is False and
            value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),'main_receiver_reference_digest')
    reference=audit_snapshot(value['graph']);actual=audit_identity(result['initial_receiver'])
    require(reference==actual,'main_initial_receiver_differs_from_accepted_reference')
    return {'reference_sha256':value['sha256'],'identical_typed_nodes':len(actual),
            'scope':'all receiver nodes, classes, parameters, frequency and child order; boundary links checked by native adapter'}


def audit_archive(value,training_raw,result,case,canonical):
    """Check complete graph/class images; boundary links retain native scope."""
    from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,audit_identity,_classes,audit_dataset_source
    from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
    require(value['kind']=='axone_network_archive' and value['schema_version']==1 and
            value['dynamic_checkpoint'] is False and value['training_attested'] is False and
            value['lineage_role']=='external_reference_only' and
            value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}) and
            value['lineage']['training_report_sha256']==hashlib.sha256(training_raw).hexdigest(),
            'main_archive_schema_digest_or_lineage')
    nodes=audit_snapshot(value['graph']);definitions=_images(value['class_definitions'])
    require(value['image_definitions_sha256']==canonical(definitions) and _classes(nodes)<=set(definitions),
            'main_archive_class_image_closure')
    declared=set()
    for definition in value['class_definitions']:
        require(definition['name'] not in declared and set(definition['dependencies'])<=declared and
                definition['snapshot']['component_class']==(definition['name'] if definition['kind']=='native_required' else definition['base_class']),
                'main_archive_class_order_or_base')
        declared.add(definition['name'])
    require(nodes['$']['class']=='NModel' and nodes['$']['frequency_hz']=='20000' and
            nodes['$']['child_order']==['DatasetMatrix','Axon','Neuron'] and
            not any(p=='$.Trainer' or p.startswith('$.Trainer.') for p in nodes),'main_archive_live_controller_or_root')
    final=copy.deepcopy(result['final_identity']);final['root_order']=['DatasetMatrix','Axon','Neuron']
    require(value['physical_identity']==final,'main_archive_not_final_training_physics')
    for label,prefix in [('tree','$.Axon'),('receiver','$.Neuron')]:
        local=audit_identity(result['final_'+label])
        expected={prefix+p[1:] for p in local}
        require({p for p in nodes if p==prefix or p.startswith(prefix+'.')}==expected,'main_archive_subtree_inventory')
        for relative,node in local.items():
            projected=copy.deepcopy(nodes[prefix+relative[1:]]);projected['path']=relative
            require(projected==node,'main_archive_node_differs_from_final_training')
    dataset={}
    for path,node in nodes.items():
        if path=='$.DatasetMatrix' or path.startswith('$.DatasetMatrix.'):
            local=copy.deepcopy(node);local['path']='$'+path[len('$.DatasetMatrix'):];dataset[local['path']]=local
    profile={'generator_class':'NPulseGeneratorTransit','amplitude':1.,'pulse_length':.001,'frequency_hz':20000,
             'frequency_deviation':0.,'use_transit_signal':False,'use_pattern_output':False}
    audit_dataset_source(dataset,{'dataset_class':'NDatasetMatrix'},profile,case['source_isi_s'])
    require(value['bindings']=={'dataset':'DatasetMatrix','tree':'Axon','receiver':'Neuron','paths':[
        {'id':f'axon_p{i}','port':f'p{i}','membrane':f'Dendrite{i}_1','soma':f'Soma{i}'} for i in range(1,5)]},
        'main_archive_declared_bindings_changed')
    return {'sha256':value['sha256'],'typed_graph_sha256':value['graph']['identity']['sha256'],
            'nodes':len(nodes),'class_images':len(definitions),'matches_final_training_nodes':True,
            'training_attested':False,'dynamic_checkpoint':False,
            'boundary_binding_replay_scope':'native cold import; Python checks retained full nodes and declared bindings'}
