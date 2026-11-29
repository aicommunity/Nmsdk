"""Independently check complete M=4 pilot records, physical edits and negative wave assignments."""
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
    data=node['parameters'][name]['data']
    if data['type']=='binary64':return struct.unpack('>d',bytes.fromhex(data['value']))[0]
    if data['type']=='boolean':
        require(type(data['value']) is bool,'pilot_boolean_parameter_type');return data['value']
    require(data['type']=='signed_integer','pilot_parameter_type');return int(data['value'])

def protected_tree(identity):
    model=copy.deepcopy(identity['model'])
    for i in range(1,4):del next(n for n in model['nodes'] if n['path']==f'$.Leaf{i}.Delay1')['parameters']['DelayTime']
    return model

def protected_receiver(identity):
    model=copy.deepcopy(identity['model'])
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

def audit_case(folder,case,source,output,auditor,canonical):
    report=read(folder/'attempt.json');protocol=report['verification_protocol'];frequency=case['frequency_hz'];M=4
    historical=read(source/case['historical_recipe']);isi=[float(v) for v in historical['target']['historical_isi_decimal_s']]
    require(report['kind']=='axone_managed_training_attempt' and report['schema_version']==1 and report['pilot_case_id']==case['id'] and
            report['source_isi_s']==isi and report['maximum_presentations']==128 and report['maximum_delay_ticks']==12000 and
            report['window_end_tick']==30000 and report['normalization']=='synapse_count' and report['maximum_synapses']==128 and
            report['receiver_channel_capacity_f']==case['receiver']['channel_capacity_f'],'pilot_declared_configuration_changed')
    require(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and
            protocol['wave_assignment']=='ordered_whole_burst' and protocol['peak_selection']=='assigned_burst_wave' and
            protocol['inputs']==[{'id':f'axon_p{i+1}','stimulus_id':f'pulse{i}'} for i in range(M)] and
            protocol['stimulus_ids']==[f'pulse{i}' for i in range(M)] and protocol['origin_stimulus_id']=='pulse0' and
            protocol['pattern_hash']==canonical(isi),'pilot_protocol_changed')
    require(report['classification_evaluated'] is False and report['portable_training_proof'] is False,'pilot_unsupported_final_claim')
    files=sorted(folder.glob('probe*.csv'),key=lambda p:int(p.stem[5:]));N=len(files)
    require(1<=N<=128 and [p.stem for p in files]==['probe'+str(i) for i in range(N)] and
            report['requested_presentations']==report['actual_presentations']==report['saved_trials']==N,'pilot_primary_presentation_count')
    presentations=[e for e in report['journal'] if e['kind']=='presentation'];captures=[];seen=set();baseline=None;templates={}
    for index,primary in enumerate(files):
        value=read(primary.with_suffix('.json'));packet=value['evidence'];observation=packet['observation'];prepared=packet['prepared'];identity=value['identity']
        require(value['kind']=='axone_managed_native_probe' and value['capture_complete'] is True and
                observation['complete'] is True and observation['sample_count']==30001,'pilot_incomplete_capture')
        require(prepared['routing']=='axone_full_burst' and prepared['base_model_revision']==prepared['effective_model_revision']==canonical(identity) and
                packet['current_base_revision']==canonical(identity),'pilot_combined_model_identity_mismatch')
        for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            typed=value[key];require(typed['valid'] is True and typed['diagnostics']==[] and canonical(typed['model'])==typed['sha256']==identity[digest],
                                     'pilot_full_typed_identity_mismatch')
        protected=(protected_tree(value['tree_model_identity']),protected_receiver(value['receiver_model_identity']),identity['source'],identity['root_order'],identity['paths'])
        if baseline is None:baseline=protected
        require(protected==baseline and identity['frequency_hz']==frequency,'pilot_unowned_physics_or_source_changed')
        require(identity['root_order']==['DatasetMatrix','Axon','Neuron','Trainer'] and
                identity['paths']==[{'id':f'axon_p{i}','port':f'p{i}','bank':f'Dendrite{i}_1','soma':f'Soma{i}'} for i in range(1,5)],
                'pilot_declared_order_or_paths_changed')
        tn={n['path']:n for n in value['tree_model_identity']['model']['nodes']};rn={n['path']:n for n in value['receiver_model_identity']['model']['nodes']}
        require(scalar(rn['$.LTZone'],'Threshold')==1. and
                {p for p in rn if re.fullmatch(r'\$\.Dendrite[0-9]+_[0-9]+',p)}=={f'$.Dendrite{i}_1' for i in range(1,5)},
                'pilot_receiver_threshold_or_short_structure_changed')
        parameters=[]
        for i in range(1,M+1):
            bank=f'$.Dendrite{i}_1';ns=scalar(rn[bank],'NumExcitatorySynapses');require(1<=ns<=128,'pilot_synapse_count_domain')
            delay=scalar(tn[f'$.Leaf{i}.Delay1'],'DelayTime');require(0<=delay<=.6,'pilot_delay_domain')
            if index==0:
                templates[i]=copy.deepcopy(rn[bank+'.ExcSynapse1']);del templates[i]['path']
                require(ns==1 and delay==.002,'pilot_initial_parameters_changed')
            for k in range(1,ns+1):
                synapse=copy.deepcopy(rn[bank+f'.ExcSynapse{k}']);del synapse['path']
                require(synapse==templates[i] and scalar(rn[bank+f'.ExcSynapse{k}'],'Resistance')==86e6,'pilot_synapse_physics_changed')
            parameters.append({'delay_ticks':math.floor(delay*frequency),'synapses':ns,'resistance':86e6})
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
                entry['within_timing']==(max(abs(low),abs(high))<=.02) and entry['within_amplitude']==(abs(measured[0]-target)<=1e-5),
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
            amplitude=measured[0]-target;within_a=abs(amplitude)<=1e-5;within_t=max(abs(low),abs(high))<=.02;exact=exact and within_a and within_t
            require(residual['trial_id']==finals[i]['trial'][1] and residual['input_id']==f'axon_p{i+1}' and residual['target_raw_potential']==target and
                    residual['measured_raw_potential']==measured[0] and residual['amplitude_residual']==amplitude and residual['amplitude_tolerance']==1e-5 and
                    abs(residual['timing_low']-low)<=1e-12 and abs(residual['timing_high']-high)<=1e-12 and residual['within_amplitude']==within_a and
                    residual['within_timing']==within_t,'pilot_final_residual_not_primary_derived')
        require(certificate['exact']==exact==report['training_complete'] and (report['state']=='Exact')==exact,'pilot_exact_claim_disagrees')
    else:require(not report['training_complete'],'pilot_negative_claims_trained')
    return {'case':case['id'],'state':report['state'],'presentations':N,'completed_observations':completed,'exact':report['training_complete'],
            'physical_negative_observation':report['physical_negative_observation'],'delay_edits':sum('delay_ticks' in e for e in edits),
            'normalization_edits':sum('synapses' in e for e in edits),'report_sha256':sha(folder/'attempt.json'),
            'trials':[{k:c[k] for k in ('primary_sha256','metadata_sha256','terminal_counts','wave_diagnostics','valid','purpose','input')} for c in captures]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_m4_archive');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_pilot_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_managed_m4_pilot_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'model_executed':False,'full_P2_accepted':False,'producer_sha256':sha(Path(__file__))}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['native_checks_passed'] is True and status['validity']=='valid' and
                status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','full_captured_native_pilot_required')
        gate=data/pointer['attempt_relative'];contract=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json');verdict=read(gate/'result.json')
        require(contract['kind']=='axone_managed_m4_pilot_contract' and verdict['expected_cases']==6 and len(contract['cases'])==4,'complete_declared_pilot_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'pilot_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'axon_m4_primary_auditor')
        directory=gate/'native-gate/native/AxoneManagedPilot'
        require({p.name for p in directory.iterdir() if p.is_dir()}=={c['id'] for c in contract['cases']},'pilot_case_inventory_changed')
        rows=[audit_case(directory/c['id'],c,source,output,auditor,canonical_model_sha256) for c in contract['cases']]
        require(source_closure(source)==runtime['source_closure'],'pilot_analysis_changed_sdk')
        result.update(analysis_complete=True,rows=rows,input_manifest_sha256=pointer['manifest']['sha256'],
                      scope='Four bounded M=4 conditions: full raw clock/source/terminal/somatic records, typed physical identities, actual edits and fresh final residuals when available. Negative wave assignments are independently recomputed. Builder checks retain native assertion scope; classification and full P2 remain open.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'cases':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
