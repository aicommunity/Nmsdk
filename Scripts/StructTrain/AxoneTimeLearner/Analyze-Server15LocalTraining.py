"""Audit physical local-learning edges, eligibility traces, batch edits and fresh verification."""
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
import socket
import struct
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,digest,name):
    require(sha(path)==digest,'local_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def scalar(node,name):
    value=node['parameters'][name]['data']
    if value['type']=='binary64':return struct.unpack('>d',bytes.fromhex(value['value']))[0]
    require(value['type']=='signed_integer','local_parameter_type');return int(value['value'])
def near(actual,expected,reason):
    require(math.isfinite(actual) and math.isfinite(expected) and math.isclose(actual,expected,rel_tol=3e-11,abs_tol=2e-13),reason)
def near_vector(actual,expected,reason):
    require(len(actual)==len(expected),reason)
    for a,b in zip(actual,expected):near(a,b,reason)
def fronts(values,threshold=.5):
    starts=[];ends=[];high=False
    for tick,value in enumerate(values):
        current=value>threshold
        if current and not high:starts.append(tick)
        if high and not current:ends.append(tick)
        high=current
    require(not high and len(starts)==len(ends),'local_censored_event')
    return starts,ends

def wave_diagnostics(rows,observation,auditor,m):
    spec=observation['specification'];minimum=spec['minimum_amplitude'];times=[r['time'] for r in rows];result=[]
    require(len(spec['baseline'])==len(observation['burst_assignments'])==m,'local_wave_dimensions')
    for channel,assignment in enumerate(observation['burst_assignments']):
        require(assignment['channel']==channel,'local_wave_channel_order')
        raw=[r[f'soma{channel+1}'] for r in rows];signal=[v-spec['baseline'][channel] for v in raw]
        maxima=auditor.measured_wave_plateaus(signal,minimum)
        clipped=(signal[0]>=minimum and signal[0]>=signal[1]) or (signal[-1]>=minimum and signal[-1]>=signal[-2])
        validity='clipped' if clipped else 'missing' if len(maxima)<m else 'ambiguous' if len(maxima)>m else 'valid'
        if validity=='valid' and any(auditor.after(e['time'],times[p[0]]) for e,p in zip(observation['stimuli'],maxima)):validity='ambiguous'
        require(assignment['validity']==validity and len(assignment['waves'])==len(maxima),'local_assignment_not_primary_derived')
        for wave,(first,last) in zip(assignment['waves'],maxima):
            near(wave['time'],times[first],'local_wave_time');near(wave['plateau_end'],times[last],'local_wave_plateau')
            require(wave['raw_potential']==raw[first]==raw[last],'local_wave_raw_value');near(wave['amplitude'],signal[first],'local_wave_amplitude')
        result.append({'channel':channel,'positive_maxima':len(maxima),'validity':validity})
    return result

def audit_rule(rows,journal,parameters,m):
    # Independent event-to-event recurrence. Production observes every native
    # tick; the exact exponential semigroup permits this sparse reconstruction.
    states=[dict(time=0.,arrival=0.,arrival_age=0.,feedback=0.,feedback_age=0.) for _ in range(m)]
    high_a=[False]*m;high_b=[False]*m;events=[];increments=[0.]*m
    for row in rows:
        for i,p in enumerate(parameters):
            a=row[f'path{i+1}']>.5;b=row[f'feedback{i+1}']>.5
            arrival=a and not high_a[i];feedback=b and not high_b[i];high_a[i]=a;high_b[i]=b
            if not(arrival or feedback):continue
            old=states[i];time=row['time'];age=(time-old['time'])/p['trace_time_constant_s'];decay=math.exp(-age)
            before={'time':time,'arrival':old['arrival']*decay,'arrival_age':(old['arrival_age']+old['arrival']*age)*decay,
                'feedback':old['feedback']*decay,'feedback_age':(old['feedback_age']+old['feedback']*age)*decay}
            lead=(p['desired_lead_s']+p['declared_feedback_latency_s'])/p['trace_time_constant_s']
            delta=p['learning_rate_s']*((before['arrival_age']-lead*before['arrival'] if feedback else 0.)-
                (before['feedback_age']+lead*before['feedback'] if arrival else 0.)-(lead if arrival and feedback else 0.))
            after=dict(before);after['arrival']+=int(arrival);after['feedback']+=int(feedback);states[i]=after;increments[i]+=delta
            events.append({'tick':int(row['tick']),'time':time,'path':i,'arrival_edge':arrival,'feedback_edge':feedback,
                'before':before,'after':after,'delay_increment_s':delta})
    require(len(journal)==len(events),'local_event_journal_inventory')
    for actual,expected in zip(journal,events):
        for key in ('tick','path','arrival_edge','feedback_edge'):require(actual[key]==expected[key],'local_edge_not_actual')
        near(actual['time'],expected['time'],'local_event_time');near(actual['delay_increment_s'],expected['delay_increment_s'],'local_update_not_local_rule')
        for key in ('before','after'):
            require(set(actual[key])==set(expected[key]),'local_trace_fields')
            for field in expected[key]:near(actual[key][field],expected[key][field],'local_trace_not_actual_event_history')
    return increments,len(events)

def audit_attempt(folder,case,output,auditor,canonical):
    report=read(folder/'attempt.json');m=case['path_count'];learning=case['learning_presentations'];budget=2*m+learning
    require(report['kind']=='axone_local_training_attempt' and report['schema_version']==1 and
        report['state'] in ('Exact','OutsideTolerance','MissingInitialReference','InvalidObservation') and
        report['classification_evaluated'] is False and report['portable_training_proof'] is False and
        report['normalization']=='frozen_receiving_banks','local_attempt_claim_changed')
    require(report['frequency_hz']==2000 and report['window_end_tick']==600 and report['maximum_delay_ticks']==200 and
        report['maximum_presentations']==budget and report['declared_learning_presentations']==report['learning_presentations']==learning and
        report['source_isi_s']==case['source_isi_s'] and report['plasticity_enabled']==case['plasticity_enabled'] and
        report['feedback_event_threshold']==.5 and report['teacher_first_isi_s']==.03,'local_declared_conditions_changed')
    require(report['rule_input_policy']=='actual_terminal_and_delivered_feedback_edges_only' and
        report['trace_reset_policy']=='fresh_traces_per_reset_presentation_fractional_delay_retained','local_information_policy_changed')
    expected_rule={'trace_time_constant_s':.02,'learning_rate_s':.005,'desired_lead_s':.001,'declared_feedback_latency_s':.002}
    require(report['rules']==[expected_rule]*m,'local_rule_parameters_changed')
    protocol=report['verification_protocol']
    require(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and
        protocol['wave_assignment']=='ordered_whole_burst' and protocol['peak_selection']=='assigned_burst_wave' and
        protocol['pattern_hash']==canonical(case['source_isi_s']) and
        protocol['inputs']==[{'id':f'axon_p{i+1}','stimulus_id':f'pulse{i}'} for i in range(m)] and
        protocol['stimulus_ids']==[f'pulse{i}' for i in range(m)] and protocol['origin_stimulus_id']=='pulse0','local_protocol_changed')
    files=sorted(folder.glob('probe*.csv'),key=lambda p:int(p.stem[5:]));journal=report['journal']
    require(len(files)==len(journal)==budget and [p.stem for p in files]==['probe'+str(i) for i in range(budget)] and
        report['requested_presentations']==report['actual_presentations']==report['complete_physical_windows']==budget,
        'local_actual_budget_or_artifact_inventory')
    extra={'observer-mode.json'} if 'feedback_revision_observers' in case else set()
    require({p.name for p in folder.iterdir()}=={'attempt.json',*(f'probe{i}.{ext}' for i in range(budget) for ext in ('csv','json'))}|extra,
        'local_extra_or_missing_primary_file')
    feedback=report['feedback_context'];require(feedback['mode']==case['feedback_mode'] and len(feedback['routes'])==m,'local_feedback_mode_changed')
    for route in feedback['routes']:
        require(route['valid'] is True and route['diagnostics']==[] and canonical(route['model'])==route['sha256'],'local_feedback_identity')
        node=next(n for n in route['model']['nodes'] if n['path']=='$')
        require(scalar(node,'DelayTime')==.002,'local_feedback_delay_changed')
    captures=[];baseline=None;seen=set();local_increments=[];event_count=0;valid_count=0
    for index,(primary,entry) in enumerate(zip(files,journal)):
        metadata=read(primary.with_suffix('.json'));packet=metadata['evidence'];observation=packet['observation'];prepared=packet['prepared'];identity=metadata['identity']
        phase='CapturingReferences' if index<m else 'LocalPlasticity' if index<m+learning else 'FinalVerification'
        input_index=index if index<m else 0 if index<m+learning else index-m-learning
        require(metadata['kind']=='axone_local_native_probe' and metadata['capture_complete'] is True and metadata['packet_preserved'] is True and
            metadata['purpose']==entry['purpose']==phase and entry['input_index']==input_index and entry['raw_complete'] is True,'local_phase_not_complete')
        revision=canonical(identity)
        require(prepared['base_model_revision']==prepared['effective_model_revision']==packet['current_base_revision']==entry['model_revision']==revision and
            prepared['model_epoch']==entry['epoch'] and prepared['input_id']==f'axon_p{input_index+1}' and
            prepared['protocol_revision']==protocol['revision'],'local_model_or_probe_context_changed')
        spec=observation['specification'];trial=(spec['run_id'],spec['trial_id'])
        require(trial not in seen and trial==(entry['run_id'],entry['trial_id']) and observation['complete'] is True and
            observation['sample_count']==601 and spec['pattern_hash']==protocol['pattern_hash'],'local_trial_not_fresh');seen.add(trial)
        for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            typed=metadata[key];require(typed['valid'] is True and typed['diagnostics']==[] and
                canonical(typed['model'])==typed['sha256']==identity[digest],'local_typed_snapshot_invalid')
        tree=copy.deepcopy(metadata['tree_model_identity']['model']);nodes={n['path']:n for n in tree['nodes']};ticks=[]
        for i in range(m):
            delay=scalar(nodes[f'$.Leaf{i+1}.Delay1'],'DelayTime');tick=math.floor(delay*2000);require(1<=tick<=200,'local_delay_domain');ticks.append(tick)
            if i<m-1:del nodes[f'$.Leaf{i+1}.Delay1']['parameters']['DelayTime']
        protected=(tree,metadata['receiver_model_identity']['model'],identity['source'],identity['paths'],identity['root_order'])
        if baseline is None:baseline=protected
        require(protected==baseline and identity['frequency_hz']==2000 and identity['root_order'][-1]=='Trainer','local_unowned_physics_changed')
        if index==0:require(ticks==[math.floor(case['initial_first_delay_s']*2000)]+[4]*(m-1),'local_initial_delay_changed')
        columns=['tick','time','source',*(f'path{i+1}' for i in range(m)),*(f'soma{i+1}' for i in range(m)),
            'lt_input','neuron_output','feedback_origin',*(f'feedback{i+1}' for i in range(m))]
        with primary.open(encoding='utf-8',newline='') as stream:
            reader=csv.DictReader(stream);require(reader.fieldnames==columns,'local_csv_columns');rows=[]
            for tick,row in enumerate(reader):
                require(None not in row and all(v is not None for v in row.values()),'local_csv_partial_row')
                actual={k:float(v) for k,v in row.items()};require(all(math.isfinite(v) for v in actual.values()) and
                    actual['tick']==tick and abs(actual['time']-tick/2000)<=1e-12,'local_raw_numeric_or_clock');rows.append(actual)
        require(len(rows)==601,'local_raw_window_length')
        source=fronts([r['source'] for r in rows]);require(source==([20+160*i for i in range(m)],[22+160*i for i in range(m)]),'local_source_events_changed')
        require(all(r['source'] in (0.,1.) for r in rows),'local_source_not_binary')
        for i in range(m):
            terminal=fronts([r[f'path{i+1}'] for r in rows]);require(len(terminal[0])==m and
                all(a>=b for a,b in zip(terminal[0],source[0])),'local_whole_packet_not_delivered')
        origin=fronts([r['feedback_origin'] for r in rows])
        if case['feedback_mode']=='physical_teacher':require(origin==([60],[62]),'local_teacher_not_actual_single_pulse')
        else:require(all(r['feedback_origin']==r['neuron_output']==0. for r in rows),'local_silent_self_mode_invented_feedback')
        for i in range(m):
            delivered=fronts([r[f'feedback{i+1}'] for r in rows])
            require(delivered==([v+4 for v in origin[0]],[v+4 for v in origin[1]]),'local_feedback_not_actual_delayed_origin')
            require(all(r[f'feedback{i+1}']==(rows[tick-4]['feedback_origin'] if tick>=4 else 0.) for tick,r in enumerate(rows)),
                'local_feedback_full_signal_not_fifo')
        diagnostics=wave_diagnostics(rows,observation,auditor,m)
        require(observation['valid']==all(d['validity']=='valid' for d in diagnostics),
            'local_observation_validity_not_primary_derived')
        projection=output/f'{folder.name}-projection{index}.csv'
        with projection.open('x',encoding='utf-8',newline='') as target:
            writer=csv.writer(target);writer.writerow(['time','stimulus',*(f'soma{i}' for i in range(m))])
            writer.writerows([[r['time'],r['source'],*(r[f'soma{i+1}'] for i in range(m))] for r in rows])
        audited=auditor.audit_axone_probe(packet,projection);valid=observation['valid'];valid_count+=int(valid)
        require(audited['valid_observation']==valid==entry['somatic_assignment_valid'] and (not valid or audited['trace_checked']),
            'local_shared_wave_audit')
        if phase=='LocalPlasticity':
            delta,events=audit_rule(rows,entry['local_events'],report['rules'],m);local_increments.append(delta);event_count+=events
        else:require(entry['local_events']==[],'local_updates_outside_plastic_phase')
        captures.append({'entry':entry,'packet':packet,'ticks':ticks,'valid':valid,'wave_diagnostics':diagnostics,
            'primary_sha256':sha(primary),'metadata_sha256':sha(primary.with_suffix('.json'))})
    require(report['completed_observations']==valid_count,'local_valid_somatic_count')
    edits=report['edit_journal'];require(len(edits)==learning,'local_batch_edit_inventory');latent=list(map(float,captures[0]['ticks']));epoch=0
    for number,(edit,increments) in enumerate(zip(edits,local_increments)):
        before=captures[m+number];after=captures[m+number+1];proposed=list(latent);candidate=list(before['ticks']);clipped=[]
        for i in range(m-1):
            unbounded=latent[i]+increments[i]*2000;proposed[i]=min(200.,max(1.,unbounded))
            if unbounded!=proposed[i]:clipped.append(i)
            candidate[i]=math.floor(proposed[i]+.5)
        changed=case['plasticity_enabled'] and candidate!=before['ticks']
        require(edit['learning_presentation']==number+1 and edit['plasticity_enabled']==case['plasticity_enabled'] and
            edit['before_epoch']==epoch==before['entry']['epoch'] and edit['before_revision']==before['entry']['model_revision'] and
            edit['before_ticks']==before['ticks'] and edit['proposed_ticks']==candidate and edit['clipped_paths']==clipped and
            edit['changed']==changed,'local_proposal_or_before_context')
        near_vector(edit['before_latent_ticks'],latent,'local_fractional_state_before');near_vector(edit['increments_s'],increments,'local_summed_update')
        near_vector(edit['proposed_latent_ticks'],proposed,'local_fractional_proposal')
        if case['plasticity_enabled']:latent=proposed
        epoch+=int(changed);actual=candidate if changed else before['ticks']
        near_vector(edit['latent_ticks'],latent,'local_fractional_state_after')
        require(edit['after_ticks']==after['ticks']==actual and edit['resulting_epoch']==epoch==after['entry']['epoch'] and
            edit['resulting_revision']==after['entry']['model_revision'] and
            (before['entry']['model_revision']!=after['entry']['model_revision'])==changed,'local_batch_not_actual_physical_edit')
    require(report['model_epoch']==epoch and report['current_model_revision']==captures[-1]['entry']['model_revision'] and
        all(c['entry']['epoch']==0 for c in captures[:m]) and
        len({c['entry']['model_revision'] for c in captures[-m:]})==1,'local_reference_or_final_epoch')
    exact=False;certificate=report.get('final_certificate')
    initial_valid=all(c['valid'] for c in captures[:m]);final_valid=all(c['valid'] for c in captures[-m:])
    if not initial_valid:
        require(certificate is None and report['state']=='MissingInitialReference','local_missing_initial_reference_claim')
    elif final_valid:
        require(certificate is not None and report['state'] in ('Exact','OutsideTolerance'),'local_missing_fresh_final_certificate')
    else:require(report['state']=='InvalidObservation','local_invalid_final_pass_claim')
    if certificate:
        require(all(c['valid'] for c in captures[:m]+captures[-m:]) and certificate['model_revision']==report['current_model_revision'] and
            certificate['model_epoch']==epoch and certificate['reference_model_revision']==captures[0]['entry']['model_revision'] and
            certificate['reference_model_epoch']==0 and len(certificate['residuals'])==m,'local_final_certificate_context')
        final=captures[-m:];anchor_observation=final[-1]['packet']['observation'];anchor=anchor_observation['peaks'][-1]
        anchor_origin=anchor_observation['stimuli'][0]['time'];exact=True
        for i,residual in enumerate(certificate['residuals']):
            observation=final[i]['packet']['observation'];peak=observation['peaks'][i];origin=observation['stimuli'][0]['time']
            target=captures[i]['packet']['observation']['peaks'][i]['raw_potential'];amplitude=peak['raw_potential']-target
            low=(peak['time']-origin)-(anchor['plateau_end']-anchor_origin) if i<m-1 else 0.
            high=(peak['plateau_end']-origin)-(anchor['time']-anchor_origin) if i<m-1 else 0.
            require(residual['trial_id']==final[i]['entry']['trial_id'] and residual['input_id']==f'axon_p{i+1}' and
                residual['target_raw_potential']==target and residual['measured_raw_potential']==peak['raw_potential'] and
                residual['amplitude_residual']==amplitude and residual['amplitude_tolerance']==1e-5,'local_final_amplitude_not_actual')
            near(residual['timing_low'],low,'local_final_timing_low');near(residual['timing_high'],high,'local_final_timing_high')
            within_amplitude=abs(amplitude)<=1e-5;within_time=max(abs(low),abs(high))<=.0001
            require(residual['within_amplitude']==within_amplitude and residual['within_timing']==within_time,'local_final_tolerance_flags')
            exact=exact and within_amplitude and within_time
        require(certificate['exact']==exact,'local_false_exact_certificate')
    require(report['training_complete']==exact and (report['state']=='Exact')==exact,'local_false_training_claim')
    if folder.name.startswith('FrozenManually'):require(exact and epoch==0,'local_aligned_frozen_control')
    elif folder.name.startswith('PhysicalTeacher'):require(epoch==1 and captures[-1]['ticks'][0]!=4 and not exact,'local_teacher_control')
    elif folder.name.startswith(('FrozenPlasticity','ReceiverActivity')):require(epoch==0 and captures[-1]['ticks']==[4]*m and not exact,'local_frozen_or_silence_control')
    elif folder.name.startswith('IdenticalPlasticPaths'):
        require(all(c['ticks'][0]==c['ticks'][1] and c['ticks'][2]==4 for c in captures),'local_symmetry_broken')
        for increments in local_increments:near(increments[0],increments[1],'local_equal_input_updates_differ')
    return {'case':folder.name,'presentations':budget,'complete_windows':budget,'learning_presentations':learning,
        'local_edge_records':event_count,'physical_edit_batches':epoch,'state':report['state'],'exact':exact,
        'full_primary_and_typed_physics_audit':True,'local_rule_independently_recomputed':True,
        'trials':[{k:c[k] for k in ('primary_sha256','metadata_sha256','wave_diagnostics')} for c in captures]}

def audit_observer_pairs(folder):
    pairs=[]
    for mode in ('Teacher','Activity'):
        names=['FullReference'+mode+'IdentityTrace','RevisionObserver'+mode+'IdentityTrace']
        roots=[folder/name for name in names];reports=[read(root/'attempt.json') for root in roots]
        modes=[read(root/'observer-mode.json') for root in roots]
        for observed,metadata,report in zip((False,True),modes,reports):
            checks=metadata['checks'];samples=6*601
            require(metadata['windows']==6 and metadata['samples_per_window']==601 and metadata['classification_evaluated'] is False and
                    checks==report['feedback_identity_checks'] and checks['every_sample_checked'] is True and
                    checks['forced_full_boundary_checks'] is True and
                    checks['mode']==('revision_observers' if observed else 'full_reference'),'local_observer_mode_changed')
            counts={key:int(checks[key]) for key in ('route_full_reads','route_cache_hits','teacher_full_reads',
                    'teacher_cache_hits','full_auxiliary_reads','teacher_normalizations')}
            require(all(value>=0 for value in counts.values()),'local_observer_negative_counter')
            if observed:
                require(counts['full_auxiliary_reads']==1 and counts['route_cache_hits']>samples-6 and
                        0<counts['route_full_reads']<counts['route_cache_hits'],'local_observer_not_exercised')
                if mode=='Teacher':
                    require(counts['teacher_cache_hits']>samples//2 and 0<counts['teacher_normalizations']<120,
                            'local_teacher_observer_not_exercised')
            else:
                require(counts['route_full_reads']==counts['route_cache_hits']==counts['teacher_full_reads']==counts['teacher_cache_hits']==0 and
                        counts['full_auxiliary_reads']>samples,'local_full_reference_not_exercised')
        hashes=[]
        for index in range(6):
            paths=[root/f'probe{index}.csv' for root in roots]
            require(paths[0].read_bytes()==paths[1].read_bytes(),'local_observer_changed_primary_samples')
            hashes.append(sha(paths[0]))
        require(modes[0]['final_delay_ticks']==modes[1]['final_delay_ticks'],'local_observer_changed_delays')
        for key in ('state','reason','training_complete','model_epoch','complete_physical_windows','learning_presentations'):
            require(reports[0][key]==reports[1][key],'local_observer_changed_outcome')
        journals=[];edits=[]
        for report in reports:
            journals.append([{key:value for key,value in entry.items() if key not in ('run_id','trial_id','model_revision')}
                             for entry in report['journal']])
            edits.append([{key:value for key,value in entry.items() if key not in ('before_revision','resulting_revision')}
                          for entry in report['edit_journal']])
        require(journals[0]==journals[1] and edits[0]==edits[1],'local_observer_changed_rule_or_edit_journal')
        pairs.append({'feedback':mode.lower(),'windows_per_mode':6,'samples_per_window':601,
                      'primary_bytewise_equal':True,'numerical_journals_equal':True,'primary_sha256':hashes,
                      'final_delay_ticks':modes[0]['final_delay_ticks']})
    return pairs

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'local_training_archive')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_local_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_local_training_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'full_P5_accepted':False,'classification':False,'producer_sha256':sha(Path(__file__)),'rows':[]}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['validity']=='valid' and status['native_checks_passed'] is True and
            status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
            status['process_evidence']['cooperative_capture']=='completed','full_captured_local_gate_required')
        gate=data/pointer['attempt_relative'];runtime=read(gate/'runtime.json');contract=read(gate/'source-protocol.json');verdict=read(gate/'result.json')
        observed=contract['kind']=='axone_local_feedback_observer_contract'
        expected=61 if observed else 53
        require((observed and contract['protocol_id']=='P5-local-feedback-observer-v1' or
            contract['kind']=='axone_local_training_contract' and contract['protocol_id'] in ('P5-local-training-v1','P5-local-training-v2')) and
            verdict['expected_cases']==len(contract['expected_test_ids'])==expected and len(contract['cases'])==(16 if observed else 8),'local_full_inventory')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'local_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'local_primary_auditor');folder=gate/'native-gate/native/AxoneLocalTraining'
        for case in contract['cases']:
            if case['scope']=='Full fixed attempt':result['rows'].append(audit_attempt(folder/case['id'].split('.',1)[1],case,output,auditor,canonical_model_sha256))
        invalid=[]
        invalid_cases=[
            ('ChangedFeedbackRouteDuringAWindowInvalidatesTheLocalObservation','changed-feedback.json','axone_local_feedback_context_changed'),
            ('CoordinatorMustResetActualFeedbackNodesBeforeEachPresentation','missing-feedback-reset.json','axone_local_coordinator_must_reset_feedback_nodes')]
        if observed:
            invalid_cases += [
                ('ChangedTeacherDatasetDelayIsRejectedByRevisionObservers','changed-teacher-dataset.json','axone_local_feedback_context_changed'),
                ('ChangedTeacherPulseWidthIsRejectedByRevisionObservers','changed-teacher-width.json','axone_local_feedback_context_changed'),
                ('ReboundFeedbackInputIsRejectedByRevisionObservers','rebound-feedback.json','invalid_model_revision'),
                ('NormalizedTeacherFrequencyStillRequiresActualOneShotState','changed-teacher-one-shot.json','axone_local_teacher_one_shot_control_changed')]
        for name,file,reason in invalid_cases:
            path=folder/name/file;report=read(path)
            require(report['state']=='InvalidObservation' and report['training_complete'] is False and report['model_epoch']==0 and
                report['edit_journal']==[] and report['reason']==reason,'local_invalid_feedback_boundary_not_preserved')
            invalid.append({'case':name,'reason':reason,'metadata_sha256':sha(path)})
        require(len(result['rows'])==(9 if observed else 5) and
                sum(row['complete_windows'] for row in result['rows'])==(52 if observed else 28),'local_full_window_inventory')
        if observed:result['observer_pairs']=audit_observer_pairs(folder)
        require(source_closure(source)==runtime['source_closure'],'local_analysis_changed_sdk')
        result.update(analysis_complete=True,invalid_observations=invalid,input_manifest_sha256=pointer['manifest']['sha256'],
            source_commit=verdict['source_commit'],native_group_cases=expected,audited_physical_cases=16 if observed else 8,
            scope='Five full attempts, 28 raw windows, delivered feedback FIFO, independent event traces and quantized physical batches, frozen/silence/symmetry controls and fresh final residuals. Two invalid-feedback boundary reports. Lease transfer and 45 regression cases retain native assertion scope. No full P5, M=4 convergence or classification claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'attempts':len(result['rows']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
