"""Recompute measured threshold proposals, actual spike decisions and cold replay from primary frames."""
from __future__ import annotations
import argparse
import copy
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

CASES=(
    'SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation',
    'RestrictedHighThresholdKeepsNoMeasuredGapAsAnHonestOutcome',
    'ReservesTheCompleteCandidateAndConfirmationInsideItsOwnBudget',
    'RejectsAnUnrelatedSynapticEditBeforeCharacterization',
    'IntegratedComparatorIsNotReplacedByItsRawInput')
CRITERION={'id':'post_anchor_target_whole_window_foil_v1','anchor':'last_stimulus',
    'begin_offset':0.,'end_offset':None,'reject_target_outside_window':True}
COLUMNS=['tick','time','source','path1','path2','soma1','soma2','lt_input','lt_decision','lt_output','neuron_output']

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,digest,name):
    require(sha(path)==digest,'calibration_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def signed(value,canonical):
    require(value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),'calibration_evidence_digest')
def rejected(action):
    try:action()
    except (RuntimeError,ValueError,KeyError):return
    raise RuntimeError('calibration_corruption_was_accepted')
def protected(identity):
    model=copy.deepcopy(identity['model']);zone=next(n for n in model['nodes'] if n['path']=='$.LTZone')
    del zone['parameters']['Threshold'];return model

def observation_window(o,after):
    require(all(isinstance(o[k],str) and o[k] for k in ('run_id','trial_id','sample_id')) and
        all(type(o[k]) in (int,float) and math.isfinite(o[k]) for k in ('begin','end','closed_at')) and
        not after(o['end'],o['begin']+.3) and not after(o['begin']+.3,o['end']) and
        not after(o['closed_at'],o['end']) and not after(o['end'],o['closed_at']) and
        len(o['samples'])==601 and o['samples'][0]['time']==o['begin'] and
        o['samples'][-1]['time']==o['closed_at'],'calibration_native_observation_window')

def capture(path,isi,label,threshold,canonical,audit_identity,helper,after):
    """Check every analogue frame against the common native observation and all raw histories."""
    value=read(path);o=value['observation'];identity=value['physical_identity']
    require(value['kind']=='axone_calibration_native_capture' and value['schema_version']==1 and value['threshold']==threshold,
        'calibration_capture_schema_or_threshold')
    require(identity['root_order']==['DatasetMatrix','Axon','Neuron'] and identity['frequency_hz']==2000 and len(identity['paths'])==2,
        'calibration_capture_passive_scope')
    typed={}
    for name in ('tree','receiver'):
        typed[name]=audit_identity(value[name+'_model_identity'])
        audit_identity(value[name+'_model_identity_after'])
        require(value[name+'_model_identity']==value[name+'_model_identity_after'] and
            value[name+'_model_identity']['sha256']==identity[name+'_sha256'],'calibration_capture_physical_mutation')
    zone=typed['receiver']['$.LTZone']
    require(helper.scalar(zone,'Threshold')==threshold,'calibration_capture_effective_threshold')
    fields={'kind','schema_version','run_id','trial_id','sample_id','label','pattern_hash','pattern_isi','reset_policy',
        'frequency_hz','begin','end','closed_at','maximum_samples','model_before','model_after','armed','complete','censored','valid','reason',
        'stimulus_onset','stimulus_times','spike_times','relative_stimulus_times','relative_spike_times','spike_count','samples',
        'evaluation_verdict','threshold_potential_source'}
    require(set(o)==fields and o['kind']=='native_recognition_trial' and o['schema_version']==2 and o['label']==label and
        o['pattern_isi']==isi and o['pattern_hash']==canonical(isi) and o['reset_policy']=='reset_per_trial' and
        o['frequency_hz']==2000 and o['maximum_samples']==601 and o['armed'] is True and o['complete'] is True and
        o['valid'] is True and o['censored'] is False and o['reason']=='window_closed' and o['evaluation_verdict'] is None and
        o['model_before']==o['model_after']==canonical(identity),'calibration_native_observation_context')
    # Native end is begin+duration in binary64, while closed_at is the last
    # actual integer-clock frame. Match the native roundoff comparison only;
    # still require exact first/last frame timestamps and the full 601 grid.
    observation_window(o,after)
    require(o['threshold_potential_source']=={'path':'$.LTZone.Potential','class':zone['class'],
        'sample_phase':'native_after_children','units':'model_units_SI_unverified'},'calibration_wrong_comparator_source')
    rows=[]
    with path.with_suffix('.csv').open(encoding='utf-8',newline='') as stream:
        reader=csv.DictReader(stream);require(reader.fieldnames==COLUMNS,'calibration_raw_columns')
        for tick,row in enumerate(reader):
            require(None not in row and all(v is not None for v in row.values()),'calibration_partial_raw_row')
            raw={key:float(v) for key,v in row.items()}
            require(all(math.isfinite(v) for v in raw.values()) and raw['tick']==tick and
                abs(raw['time']-o['begin']-tick/2000)<=1e-12,'calibration_raw_grid_or_numbers');rows.append(raw)
    require(len(rows)==601,'calibration_raw_window_incomplete')
    actual={'stimulus':[],'spike':[]};watermarks={'stimulus':None,'spike':None}
    for raw,frame in zip(rows,o['samples']):
        require(set(frame)=={'time','stimulus','lt_output','soma','stimulus_history','spike_history','lt_potential'} and
            frame['time']==raw['time'] and frame['stimulus']==raw['source'] and frame['lt_output']==raw['lt_output'] and
            frame['soma']==[raw['soma1'],raw['soma2']] and frame['lt_potential']==raw['lt_decision'],
            'calibration_native_frame_disagrees_with_raw')
        for kind in actual:
            history=frame[kind+'_history'];previous=None
            require(isinstance(history,list),'calibration_missing_raw_event_history')
            for event in history:
                require(type(event) in (int,float) and math.isfinite(event) and not after(event,raw['time']) and
                    (previous is None or event>previous),'calibration_invalid_raw_event_history');previous=event
                if (watermarks[kind] is None or event>watermarks[kind]) and not after(o['begin'],event):actual[kind].append(event)
            if previous is not None and (watermarks[kind] is None or previous>watermarks[kind]):watermarks[kind]=previous
    require(actual['stimulus']==o['stimulus_times'] and actual['spike']==o['spike_times'] and len(actual['stimulus'])==len(isi) and
        o['spike_count']==len(actual['spike']) and o['stimulus_onset']==actual['stimulus'][0],
        'calibration_events_not_derived_from_raw_histories')
    for name in ('stimulus','spike'):
        require(o['relative_'+name+'_times']==[t-actual['stimulus'][0] for t in actual[name]],'calibration_relative_event_times')
    planned=o['begin']
    for interval,event in zip(isi,actual['stimulus']):
        planned+=interval;require(not after(planned,event) and not after(event,planned+1/2000),'calibration_wrong_actual_packet')
    # Event histories and the recorded output provide independent representations
    # of the same actual spikes. Never infer spikes from an analogue crossing.
    for key,kind in (('source','stimulus'),('lt_output','spike')):
        fronts=[];high=False
        for raw in rows:
            require(raw[key] in (0.,1.),'calibration_nonbinary_native_output')
            if raw[key]>.5 and not high:fronts.append(raw['time'])
            high=raw[key]>.5
        require(len(fronts)==len(actual[kind]) and all(abs(a-b)<=1e-12 for a,b in zip(fronts,actual[kind])),
            'calibration_native_histories_disagree_with_actual_output')
    # Existing event extractor is intentionally shared with the passive audit.
    source_events=helper.events([r['source'] for r in rows],.5)
    require(source_events==value['source_events'] and all(not e['right_censored'] and e['end_tick']-e['onset_tick']==2 for e in source_events),
        'calibration_source_event_metadata')
    require(helper.events([r['neuron_output'] for r in rows],.5)==value['neuron_output_events'],'calibration_neuron_event_metadata')
    return value,o,max(abs(r['lt_input']-r['lt_decision']) for r in rows)

def proposal(value,observations,canonical,after,lower_limit,upper_limit):
    """Independent binary64 bracket derivation; runtime uses the shared C++ implementation."""
    signed(value,canonical);require(value['kind']=='timelearner_threshold_proposal' and value['schema_version']==1 and
        value['algorithm']=='nonspiking-native-ltz-bracket-v2' and value['calibrated'] is False and value['evaluation_verdict'] is None,
        'calibration_proposal_claim')
    require(value['training_pattern_hash']==canonical([.01,.08]) and value['model_revision']==observations[0]['model_before'] and
        value['minimum_threshold']==lower_limit and value['maximum_threshold']==upper_limit and
        value['anchor']=='last_stimulus' and value['begin_offset']==0 and value['end_offset'] is None and
        value['reject_target_outside_window'] is True,'calibration_proposal_context')
    target_inside=[];foil_full=[];target_outside=[];records=[]
    for o in sorted(observations,key=lambda o:(o['run_id'],o['trial_id'])):
        require(o['spike_times']==[] and o['model_before']==value['model_revision'] and
            o['threshold_potential_source']['path']==value['threshold_potential_path'] and
            o['threshold_potential_source']['class']==value['threshold_potential_class'],'calibration_characterization_not_nonspiking')
        begin=o['stimulus_times'][-1];end=o['end'];inside=[];outside=[];full=[]
        for s in o['samples']:
            full.append(s['lt_potential']);(outside if after(begin,s['time']) or after(s['time'],end) else inside).append(s['lt_potential'])
        require(inside,'calibration_missing_response_samples')
        if o['label']=='target':target_inside.append(max(inside));target_outside.extend(outside)
        else:foil_full.extend(full)
        records.append({**{k:o[k] for k in ('run_id','trial_id','sample_id','label','pattern_hash','begin','end')},
            'response_begin':begin,'response_end':end,'maximum_inside':max(inside),'maximum_outside':max(outside) if outside else None,
            'maximum_full':max(full),'observation_sha256':canonical(o)})
    target=min(target_inside);foil=max(foil_full);outside=max(target_outside) if target_outside else None
    lower=max(lower_limit,foil,outside if outside is not None else lower_limit);upper=min(upper_limit,target)
    middle=float((Fraction(lower)+Fraction(upper))/2)
    threshold=next((x for x in (middle,lower_limit,upper_limit) if math.isfinite(x) and lower_limit<=x<=upper_limit and
        x>foil and x<target and (outside is None or x>outside)),None)
    status='proposed' if threshold is not None else 'no_representable_threshold' if lower<upper else 'no_measured_gap'
    expected={'target_minimum_inside':target,'foil_maximum_full':foil,'target_maximum_outside':outside,
        'lower_bound':lower,'upper_bound':upper,'threshold':threshold,'status':status,'trials':records}
    require(all(value[k]==v for k,v in expected.items()),'calibration_proposal_not_derived_from_measured_comparator')
    return {'status':status,'threshold':threshold,'target_maximum':target,'foil_maximum':foil,'early_target_maximum':outside}

def assessment(value,observations,canonical,after,counts):
    signed(value,canonical);require(len(observations)==3 and len({o['run_id'] for o in observations})==1 and
        len({o['model_before'] for o in observations})==1,'calibration_assessment_context')
    rows=[];previous=None
    for o in observations:
        require(previous is None or after(o['begin'],previous),'calibration_assessment_window_order');previous=o['end']
        begin=o['stimulus_times'][-1];end=o['end'];early=[];inside=[];late=[]
        for event in o['spike_times']:
            (early if after(begin,event) else late if after(event,end) else inside).append(event)
        target=o['label']=='target';hit=bool(inside) if target else bool(o['spike_times'])
        rows.append({**{k:o[k] for k in ('run_id','trial_id','sample_id','label','pattern_hash','reset_policy','begin','end')},
            'response_begin':begin,'response_end':end,'spike_count':len(o['spike_times']),'inside_spikes':inside,'early_spikes':early,
            'late_spikes':late,'classification':('TP' if hit else 'FN') if target else ('FP' if hit else 'TN'),
            'target_violation':target and (not hit or bool(early or late)),'observation_sha256':canonical(o)})
    pooled=counts(rows);violations=sum(r['target_violation'] for r in rows);foils=pooled['FP']
    expected={'kind':'native_threshold_response_assessment','schema_version':1,'algorithm':'post-anchor-target-whole-window-foil-v1',
        'run_id':observations[0]['run_id'],'model_revision':observations[0]['model_before'],'training_pattern_hash':canonical([.01,.08]),
        'criterion':CRITERION,'validity':'valid','complete_observation_set':True,'criterion_met':violations==foils==0,
        'target_violations':violations,'foil_responses':foils,'pooled_counts':pooled,'by_reset_policy':{'reset_per_trial':pooled},
        'trials':sorted(rows,key=lambda r:(r['run_id'],r['trial_id'])),'calibrated':False,'evaluation_verdict':None}
    require({k:v for k,v in value.items() if k!='sha256'}==expected,'calibration_spiking_assessment_not_derived_from_actual_histories')
    return pooled

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','managed-helper','readout-helper','learned-helper','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256','managed-helper-sha256','readout-helper-sha256','learned-helper-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'calibration_archive_seal');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_calibration_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_threshold_calibration_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'full_P6_accepted':False,'producer_sha256':sha(Path(__file__)),'rows':[],'training_rows':[]}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status'];require(status['role']=='native' and status['validity']=='valid' and
            status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed' and
            status['process_evidence']['runtime_provenance']=='loaded_files_captured' and status['process_evidence']['cooperative_capture']=='completed',
            'full_captured_calibration_gate_required')
        gate=data/pointer['attempt_relative'];runtime=read(gate/'runtime.json');contract=read(gate/'source-protocol.json');verdict=read(gate/'result.json')
        require(contract['kind']=='axone_threshold_calibration_contract' and contract['protocol_id'] in ('P6-threshold-calibration-v1','P6-threshold-calibration-v2','P6-threshold-calibration-v3') and
            verdict['expected_cases']==len(contract['expected_test_ids'])==63 and contract['cases']==['AxoneCalibrationCheck.'+name for name in CASES],
            'calibration_full_inventory')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_identity,audit_snapshot,_classes
        from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
        from Scripts.StructTrain.TimeLearner.native_evidence import after
        from Scripts.StructTrain.TimeLearner.recognition_metrics import _counts
        require(source_closure(source)==runtime['source_closure'],'calibration_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'calibration_primary_audit')
        managed=module(args.managed_helper,args.managed_helper_sha256,'calibration_managed_audit')
        readout=module(args.readout_helper,args.readout_helper_sha256,'calibration_passive_audit')
        learned=module(args.learned_helper,args.learned_helper_sha256,'calibration_transition_audit')
        # The event extractor and typed scalar reader serve separate existing helpers.
        class Primary:
            events=staticmethod(readout.events)
            scalar=staticmethod(managed.scalar)
        folder=gate/'native-gate/native/AxoneManagedTraining';total=0
        for index,name in enumerate(CASES):
            current=folder/name;case_output=output/name;case_output.mkdir()
            training=managed.audit_attempt(current,case_output,auditor,canonical,
                fixture_name='CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification')
            training['actual_fixture']=name;result['training_rows'].append(training)
            archive,original_nodes,report_sha=learned.audit_transition(current,True,canonical,audit_identity,audit_snapshot,_images,_classes)
            negative=index==3;report=read(current/('calibration-invalid.json' if negative else 'calibration.json'))
            expected_state=('Confirmed','NoMeasuredGap','BudgetExhausted','InvalidObservation','Confirmed')[index]
            expected_count=(9,3,3,0,9)[index]
            require(report['kind']=='axone_threshold_calibration_attempt' and report['schema_version']==1 and report['state']==expected_state and
                report['calibration_complete'] is (index in (0,4)) and report['export_ready'] is (index in (0,4)) and
                report['requested_presentations']==report['actual_presentations']==report['completed_observations']==expected_count and
                report['training_attested'] is False and report['training_certificate_transferred'] is False and
                report['independent_test_performed'] is False and report['raw_lt_input_is_separate'] is True and
                report['initial_threshold']==1. and report['maximum_presentations']==(3 if index==2 else 32),
                'calibration_attempt_state_or_budget')
            require(report['training_pattern_hash']==canonical([.01,.08]) and report['proposal_algorithm']=='nonspiking-native-ltz-bracket-v2' and
                report['response_algorithm']=='post-anchor-target-whole-window-foil-v1' and report['response_anchor']=='last_stimulus' and
                report['response_begin_offset']==0 and report['response_end_offset'] is None and report['reject_target_outside_window'] is True,
                'calibration_attempt_algorithms_changed')
            captures=[];observations=[];difference=0.;base_receiver=None
            for number in range(expected_count):
                phase=('Characterization','Candidate','Confirmation')[number//3];slot=number%3
                second=(.08,.04,.12)[slot];label='target' if slot==0 else 'foil'
                threshold=1. if phase=='Characterization' else report['proposed_threshold']
                value,o,delta=capture(current/f'calibration-probe{number}.json',[.01,second],label,threshold,canonical,audit_identity,Primary,after)
                require(value['purpose']==phase and o['run_id']==report['run_id']+'/'+phase and
                    o['trial_id']==o['sample_id']==('target','foil40','foil120')[slot], 'calibration_phase_identity')
                require(value['physical_identity']['tree_sha256']==archive['physical_identity']['tree_sha256'] and
                    value['physical_identity']['source']==archive['physical_identity']['source'],'calibration_changed_source_or_tree')
                receiver=protected(value['receiver_model_identity']);base_receiver=receiver if base_receiver is None else base_receiver
                require(receiver==base_receiver and receiver==protected(read(current/'probe0.json')['receiver_model_identity']),
                    'calibration_edited_nonowned_receiving_physics')
                require(report['journal'][number]=={k:value[k] for k in ('purpose','threshold','observation','physical_identity','tree_model_identity','receiver_model_identity')},
                    'calibration_journal_not_bound_to_primary')
                captures.append(value);observations.append(o);difference=max(difference,delta)
            require(len(report['journal'])==expected_count and len(list(current.glob('calibration-probe*.csv')))==expected_count,
                'calibration_primary_inventory');total+=expected_count
            row={'case':name,'state':expected_state,'actual_presentations':expected_count,'largest_input_decision_difference':difference,
                'report_sha256':sha(current/('calibration-invalid.json' if negative else 'calibration.json'))}
            if not negative:
                row['proposal']=proposal(report['proposal'],observations[:3],canonical,after,1. if index==1 else 1e-9,1.)
                require(report['proposed_threshold']==row['proposal']['threshold'],'calibration_report_proposal_mismatch')
            if index in (0,4):
                require(report['expected_current_threshold']==report['proposed_threshold'] and 0<report['proposed_threshold']<1,
                    'calibration_selected_threshold')
                edit=report['threshold_edit'];audit_identity(edit['before']);audit_identity(edit['after'])
                require(protected(edit['before'])==protected(edit['after']) and edit['before']==captures[0]['receiver_model_identity'] and
                    edit['after']==captures[3]['receiver_model_identity'] and edit['before_physical_identity']==captures[0]['physical_identity'] and
                    edit['after_physical_identity']==captures[3]['physical_identity'] and edit['original_threshold']==1. and
                    edit['proposed_threshold']==report['proposed_threshold'],'calibration_threshold_edit_scope')
                row['candidate_counts']=assessment(report['candidate_assessment'],observations[3:6],canonical,after,_counts)
                row['confirmation_counts']=assessment(report['fresh_confirmation_assessment'],observations[6:9],canonical,after,_counts)
                require(observations[6]['begin']>observations[5]['end'] and observations[6]['run_id']!=observations[3]['run_id'],
                    'calibration_confirmation_reused_candidate')
            else:
                require(report['threshold_edit']==report['candidate_assessment']==report['fresh_confirmation_assessment']=={} and
                    report['expected_current_threshold']==1.,'calibration_negative_changed_threshold')
            if negative:
                edit=read(current/'calibration-invalid-edit.json')
                before_nodes=audit_identity(edit['before_full_identity']);after_nodes=audit_identity(edit['after_full_identity'])
                require(edit['before_full_identity']==archive['graph']['identity'] and
                    managed.scalar(before_nodes['$.Neuron.Dendrite1_1.ExcSynapse1'],'Resistance')==86e6 and
                    managed.scalar(after_nodes['$.Neuron.Dendrite1_1.ExcSynapse1'],'Resistance')==43e6,'calibration_foreign_edit_not_typed')
                before_model=copy.deepcopy(edit['before_full_identity']['model']);after_model=copy.deepcopy(edit['after_full_identity']['model'])
                for model in (before_model,after_model):
                    del next(n for n in model['nodes'] if n['path']=='$.Neuron.Dendrite1_1.ExcSynapse1')['parameters']['Resistance']
                require(before_model==after_model,'calibration_foreign_control_changed_other_physics')
                require(edit['kind']=='axone_calibration_foreign_edit' and edit['before']==archive['physical_identity'] and
                    edit['resistance_before']==86e6 and edit['resistance_after']==43e6 and edit['presentations_after_edit']==0 and
                    edit['calibration_complete'] is False and edit['after']['tree_sha256']==edit['before']['tree_sha256'] and
                    edit['after']['receiver_sha256']!=edit['before']['receiver_sha256'] and
                    report['reason']=='axone_calibration_unowned_receiver_or_threshold_changed','calibration_foreign_edit_control')
            if index!=4:require(difference==0.,'calibration_default_threshold_zone_changed')
            else:
                check=read(current/'integrated-calibration-check.json');zone=original_nodes['$.Neuron.LTZone']
                require(zone['class']=='AxoneCalibrationIntegrated_Comparator' and managed.scalar(zone,'TimeConstant')==.00144 and
                    check['largest_raw_input_decision_difference']==difference and difference>1e-8 and
                    check['calibration_complete'] is True and check['separate_engineering_profile'] is True,
                    'calibration_integrating_control_not_actual')
            if index==0:
                for change in (lambda value:value.__setitem__('closed_at',value['closed_at']+1/2000),
                    lambda value:value.__setitem__('end',value['end']+1/2000),
                    lambda value:value['samples'].pop()):
                    altered_window=copy.deepcopy(observations[6]);change(altered_window)
                    rejected(lambda:observation_window(altered_window,after))
                row['missed_tick_or_incomplete_window_corruptions_rejected']=3
                # Re-sign mutations to ensure the mathematical/response checks,
                # rather than the outer digest check, reject forged claims.
                altered=copy.deepcopy(report['proposal']);altered['threshold']=1.
                altered['sha256']=canonical({k:v for k,v in altered.items() if k!='sha256'})
                rejected(lambda:proposal(altered,observations[:3],canonical,after,1e-9,1.))
                altered_observations=copy.deepcopy(observations[:3])
                altered_observations[1]['samples'][0]['lt_potential']=report['proposal']['target_minimum_inside']+1.
                rejected(lambda:proposal(report['proposal'],altered_observations,canonical,after,1e-9,1.))
                altered=copy.deepcopy(report['candidate_assessment']);altered['criterion_met']=False
                altered['sha256']=canonical({k:v for k,v in altered.items() if k!='sha256'})
                rejected(lambda:assessment(altered,observations[3:6],canonical,after,_counts))
                altered_observations=copy.deepcopy(observations[3:6]);altered_observations[0]['spike_times']=[altered_observations[0]['begin']]
                rejected(lambda:assessment(report['candidate_assessment'],altered_observations,canonical,after,_counts))
                row['re_signed_or_primary_math_corruptions_rejected']=4
                calibrated,new_nodes=learned.package(current/'calibrated-archive.json',report_sha,canonical,audit_snapshot,_images,_classes,
                    threshold=report['proposed_threshold'])
                old=copy.deepcopy(original_nodes);new=copy.deepcopy(new_nodes)
                for nodes in (old,new):del nodes['$.Neuron.LTZone']['parameters']['Threshold']
                require(old==new and calibrated['physical_identity']['tree_sha256']==archive['physical_identity']['tree_sha256'] and
                    calibrated['physical_identity']['receiver_sha256']==captures[3]['physical_identity']['receiver_sha256'],
                    'calibration_archive_changed_other_physics')
                groups=[]
                for phase in ('heldout_before','heldout_after'):
                    group=[]
                    for slot,second in enumerate((.08,.06,.10)):
                        stem=phase+'_'+('test_target','test_foil60','test_foil100')[slot]
                        value,o,delta=capture(current/(stem+'.json'),[.01,second],'target' if slot==0 else 'foil',
                            report['proposed_threshold'],canonical,audit_identity,Primary,after)
                        require(value['purpose']=='independent_frozen_test' and value['physical_identity']==calibrated['physical_identity'] and
                            o['run_id']==phase and o['trial_id']==o['sample_id']==stem[len(phase)+1:], 'calibration_frozen_heldout_context')
                        require((slot!=0 or o['begin']==0.) and o['pattern_hash'] not in {canonical([.01,.04]),canonical([.01,.12])},
                            'calibration_heldout_reuses_calibration_foil');group.append(o)
                    groups.append(assessment(read(current/(phase+'-assessment.json')),group,canonical,after,_counts))
                require(groups[0]==groups[1] and all((current/('heldout_before_'+stem+'.csv')).read_bytes()==
                    (current/('heldout_after_'+stem+'.csv')).read_bytes() for stem in ('test_target','test_foil60','test_foil100')),
                    'calibration_cold_replay_raw_or_counts_differ')
                check=read(current/'calibration-replay.json');require(check['kind']=='axone_calibrated_frozen_replay' and
                    check['original_archive_sha256']==archive['sha256'] and check['calibrated_archive_sha256']==calibrated['sha256'] and
                    check['calibration_report_sha256']==row['report_sha256'] and check['all_test_csv_bytes_equal'] is True and
                    check['pooled_counts']==groups[0] and check['engineering_only'] is True and check['main_M4_test_performed'] is False and
                    check['restored_training_certificate'] is False,'calibration_replay_claim')
                row.update(independent_counts=groups[0],all_six_heldout_csv_bytes_checked=True);total+=6
            result['rows'].append(row)
        require(total==30 and len(result['training_rows'])==5 and source_closure(source)==runtime['source_closure'],
            'calibration_audit_inventory_or_sdk_change')
        result.update(analysis_complete=True,source_commit=verdict['source_commit'],input_manifest_sha256=pointer['manifest']['sha256'],
            calibration_windows=24,independent_replay_windows=6,native_group_cases=63,
            scope='Five separately trained M=2 engineering controls, 24 complete calibration windows, six held-out/cold-replay windows. Actual comparator frames, native event histories, independent binary64 proposal and all shared response decisions re-derived. Valid independent FP are retained. Lifecycle and allocation identity remain native assertion scope. No main M=4 Test, statistical sensitivity, restored certificate or full P6 acceptance.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'cases':len(result['rows']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
