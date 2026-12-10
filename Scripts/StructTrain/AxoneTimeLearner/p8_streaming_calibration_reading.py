"""Independently read complete scientific P8 Cal, one full window at a time.

Every schema3 frame is validated. Compact per-trial extrema reconstruct the
nonspiking bracket with exact rational averaging. Complete physical images
bind every threshold change. Valid NoGap/rejected/failed-confirmation outcomes
remain negative outcomes, rather than reader errors or confirmed calibration.
"""
import copy
from fractions import Fraction
import math
import re
import struct

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import (
    audit_observation,audit_shared_window,close,number)
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_series import response
from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import identity
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def need(condition,reason):
    if not condition:raise ValueError('p8_streaming_Cal_'+reason)


def requests(source,phase,ordinal):
    need(phase in ('Characterization','Candidate','Confirmation') and type(ordinal) is int and ordinal>=0,'phase_and_ordinal')
    trial=source['trials'][ordinal%len(source['trials'])]
    return [dict(receiver_id=r['receiver_id'],run_id='P8_scientific_Cal/'+phase+'/'+r['receiver_id'],trial_id='window'+str(ordinal),
        sample_id=trial['sample_id'],label='target' if trial['sample_id']==r['target_sample_id'] else 'foil',
        pattern_isi=trial['isi_s'],source_ticks=trial['source_ticks'],frequency_hz=source['frequency_hz'],
        end_tick=source['end_tick'],soma_channels=4) for r in source['recipients']]


def feature(observation,request):
    checked=audit_observation(observation,request);need(not checked['native_spike_times'],'nonspiking_characterization_required')
    begin=observation['stimulus_times'][-1];end=observation['end'];inside=-math.inf;outside=None;full=-math.inf
    for frame in observation['samples']:
        time,potential=number(frame['time']),number(frame['lt_potential']);full=max(full,potential)
        if (time>=begin or close(time,begin)) and (time<=end or close(time,end)):inside=max(inside,potential)
        else:outside=potential if outside is None else max(outside,potential)
    need(math.isfinite(inside) and math.isfinite(full),'response_samples')
    row=dict(**{key:observation[key] for key in ('run_id','trial_id','sample_id','label','pattern_hash','begin','end')},
        response_begin=begin,response_end=end,maximum_inside=inside,maximum_outside=outside,
        maximum_full=full,observation_sha256=checked['observation_sha256'])
    descriptor=observation['threshold_potential_source']
    return dict(row=row,revision=observation['model_before'],path=descriptor['path'],zone_class=descriptor['class'])


def proposal(features,target_hash,minimum,maximum):
    need(features and 0<minimum<=maximum,'proposal_input')
    values=sorted(features,key=lambda f:(f['row']['run_id'],f['row']['trial_id']))
    context={(v['revision'],v['path'],v['zone_class']) for v in values};need(len(context)==1,'one_characterization_context')
    revision,path,zone_class=next(iter(context));rows=[v['row'] for v in values]
    targets=[r for r in rows if r['label']=='target'];foils=[r for r in rows if r['label']=='foil']
    need(len(targets)==1 and len(foils)==16 and targets[0]['pattern_hash']==target_hash and
        all(r['pattern_hash']!=target_hash for r in foils),'own_target_and_sixteen_Cal_foils')
    target=min(r['maximum_inside'] for r in targets);foil=max(r['maximum_full'] for r in foils)
    peaks=[r['maximum_outside'] for r in targets if r['maximum_outside'] is not None];outside=max(peaks) if peaks else None
    lower=max(minimum,foil,outside if outside is not None else minimum);upper=min(maximum,target)
    midpoint=float((Fraction(lower)+Fraction(upper))/2)
    selected=next((v for v in (midpoint,minimum,maximum) if minimum<=v<=maximum and v>foil and v<target and
        (outside is None or v>outside)),None)
    status='proposed' if selected is not None else 'no_representable_threshold' if lower<upper else 'no_measured_gap'
    value=dict(kind='timelearner_threshold_proposal',schema_version=1,algorithm='nonspiking-native-ltz-bracket-v2',
        model_revision=revision,training_pattern_hash=target_hash,threshold_potential_path=path,threshold_potential_class=zone_class,
        minimum_threshold=minimum,maximum_threshold=maximum,anchor='last_stimulus',begin_offset=0.,end_offset=None,
        reject_target_outside_window=True,target_minimum_inside=target,foil_maximum_full=foil,target_maximum_outside=outside,
        lower_bound=lower,upper_bound=upper,threshold=selected,status=status,trials=rows,calibrated=False,evaluation_verdict=None)
    value['sha256']=digest(value);return value


def threshold(image):
    identity(image,4);nodes=[n for n in image['model']['nodes'] if n['path']=='$.LTZone'];need(len(nodes)==1,'one_LT_zone')
    parameter=nodes[0]['parameters']['Threshold'];data=parameter['data']
    need(parameter['binding'] is False and data['type']=='binary64' and type(data['value']) is str and
        re.fullmatch('[0-9a-f]{16}',data['value']),'typed_threshold_binary64')
    value=struct.unpack('>d',bytes.fromhex(data['value']))[0]
    need(math.isfinite(value) and value>0,'actual_threshold')
    return value,parameter


class CalibrationStream:
    def __init__(self,source,summary):
        need(source['kind']=='axone_p8_joint_calibration_source' and source['schema_version']==1 and
            source['frequency_hz']==20000 and source['end_tick']==30000 and source['M']==4,'exact_source_design')
        self.source,self.summary=source,summary;self.ids=[r['receiver_id'] for r in source['recipients']]
        self.trials=source['trials'];self.count=0;self.previous_end=None;self.tree_sha=None;self.initial={};self.latest={};self.final_images={}
        need(len(self.ids)==source['receiver_count'] and len(set(self.ids))==len(self.ids) and
            1<=len(self.ids)<=16 and len(source['foil_sample_ids'])==16,'complete_receiver_and_foil_roster')
        targets={r['target_sample_id'] for r in source['recipients']};foils=source['foil_sample_ids'];samples=[t['sample_id'] for t in self.trials]
        need(len(set(foils))==16 and not targets.intersection(foils) and len(set(samples))==len(samples) and
            set(samples)==targets.union(foils) and set(samples[:len(targets)])==targets and samples[len(targets):]==foils,'exact_unique_global_trial_design')
        need(summary['kind']=='axone_arbor_threshold_calibration' and summary['schema_version']==1 and summary['run_id']=='P8_scientific_Cal' and
            summary['finished'] is True and summary['state']=='Finished' and summary['reason']=='','terminal_Cal')
        need(summary['independent_test_performed'] is summary['training_attested'] is summary['full_P8_accepted'] is False and
            summary['other_receivers_targets_used_for_primary_calibration'] is False and summary['potentials_in_arbitrary_model_units'] is True and
            summary['proposal_algorithm']==source['proposal_algorithm'] and summary['response_algorithm']==source['response_algorithm'],'Cal_scope')
        self.n=len(self.trials);self.total=summary['completed_global_observations'];self.rows=summary['recipients']
        need(self.n==source['unique_target_classes']+16 and source['maximum_global_presentations']==3*self.n and
            type(self.total) is int and self.total in (self.n,2*self.n,3*self.n) and
            summary['requested_global_presentations']==summary['actual_global_presentations']==self.total and
            summary['maximum_global_presentations']==source['maximum_global_presentations'] and len(summary['journal'])==self.total,'complete_phase_counts')
        need([r['receiver_id'] for r in self.rows]==self.ids,'reported_receiver_order')
        refs=[r['window_reference'] for r in summary['journal']];need(len(set(refs))==self.total,'unique_actual_windows')
        self.features={rid:[] for rid in self.ids};self.decisions={rid:{'Candidate':[],'Confirmation':[]} for rid in self.ids}
        self.edits={e['receiver_id']:e for e in summary['threshold_edits']}
        need(len(self.edits)==len(summary['threshold_edits']),'unique_threshold_edits')
        active=[r['receiver_id'] for r in self.rows if r['state'] not in ('NoMeasuredGap','BudgetExhausted')]
        need(list(self.edits)==active,'threshold_edit_order')
        for declared,row in zip(source['recipients'],self.rows):
            need(declared['response']==dict(anchor='last_stimulus',begin_offset_s=0.,end_offset_s=None,reject_target_outside_window=True),
                'declared_response_policy_is_preserved')
            need(row['target_sample_id']==declared['target_sample_id'] and row['primary_calibration_samples']==
                [declared['target_sample_id'],*source['foil_sample_ids']] and row['state'] in
                ('NoMeasuredGap','BudgetExhausted','CandidateRejected','ConfirmationFailed','Confirmed') and
                row['calibration_confirmed'] is (row['state']=='Confirmed'),'declared_recipient_state')
            if row['receiver_id'] not in self.edits:
                need(number(row['initial_threshold'])==number(row['current_threshold']),'inactive_threshold_unchanged');continue
            edit=self.edits[row['receiver_id']];before,after=edit['before'],edit['after'];first,initial_parameter=threshold(before);final,_=threshold(after)
            need(edit['only_parameter']=='LTZone.Threshold' and first==row['initial_threshold']==edit['initial_threshold'] and
                final==row['current_threshold']==edit['proposed_threshold']==row['proposal']['threshold'],'actual_threshold_edit')
            restored=copy.deepcopy(after['model']);zone=next(n for n in restored['nodes'] if n['path']=='$.LTZone')
            zone['parameters']['Threshold']=copy.deepcopy(initial_parameter)
            need(restored==before['model'],'only_threshold_parameter_changed')

    def consume(self,reference,packet):
        need(self.count<self.total and type(packet) is list and len(packet)==1+len(self.ids),'next_full_joint_window')
        ordinal=self.count;entry=self.summary['journal'][ordinal];phase=('Characterization','Candidate','Confirmation')[ordinal//self.n]
        trial=self.trials[ordinal%self.n];expected=requests(self.source,phase,ordinal)
        need(entry['ordinal']==ordinal and entry['purpose']==phase and entry['sample_id']==trial['sample_id'] and
            entry['window_reference']==reference,'actual_journal_window_binding')
        native=[r['native'] for r in packet[1:]];checked=audit_shared_window(native,expected)
        need(entry['observation_sha256']==[checked['receivers'][rid]['observation_sha256'] for rid in self.ids],'all_native_hashes')
        joint=packet[0];tree=identity(joint['tree_before']);need(identity(joint['tree_after'])==tree,'tree_unchanged_inside_Cal')
        if self.tree_sha is None:self.tree_sha=tree
        need(tree==self.tree_sha and joint['samples']==30001,'same_frozen_trained_tree')
        first=checked['receivers'][self.ids[0]]
        need(self.previous_end is None or first['begin']>self.previous_end,'monotonic_global_Cal_clock');self.previous_end=first['end']
        thresholds=[]
        for rid,row,declared,envelope,observation,q in zip(self.ids,self.rows,self.source['recipients'],packet[1:],native,expected):
            need(envelope['receiver_id']==rid,'all_physical_recipients_in_order');physical=envelope['physical']
            before,after=physical['model_before'],physical['model_after'];identity(before,4);need(after==before,'receiver_unchanged_inside_window')
            need(observation['model_before']==observation['model_after']==digest(dict(tree=tree,receiver=before['sha256'],frequency_hz=20000)),
                'native_revision_bound_to_actual_tree_and_receiver_images')
            value,_=threshold(before);required=row['initial_threshold'] if phase=='Characterization' else row['current_threshold']
            need(value==required,'actual_window_threshold_history');thresholds.append(value)
            if rid not in self.initial:self.initial[rid]=before
            wanted=self.initial[rid] if phase=='Characterization' or rid not in self.edits else self.edits[rid]['after']
            need(before==wanted and (rid not in self.edits or self.initial[rid]==self.edits[rid]['before']),'all_window_physical_images')
            self.latest[rid]=dict(model_sha256=before['sha256'],threshold=value)
            self.final_images[rid]=before
            primary=q['label']=='target' or q['sample_id'] in self.source['foil_sample_ids']
            if not primary:continue
            if phase=='Characterization':self.features[rid].append(feature(observation,q))
            else:self.decisions[rid][phase].append(response(checked['receivers'][rid],target=q['label']=='target',begin_offset=0.,end_offset=None))
        need(entry['thresholds']==thresholds,'declared_and_measured_thresholds')
        self.count+=1
        return dict(complete=True,ordinal=ordinal,phase=phase,receivers=len(self.ids),native_samples=30001*len(self.ids),
            tree_sha256=tree,all_native_frames_read=True,all_threshold_images_checked=True)

    def finish(self):
        need(self.count==self.total,'every_declared_Cal_window_read');results=[]
        for rid,row,declared in zip(self.ids,self.rows,self.source['recipients']):
            target=next(t for t in self.trials if t['sample_id']==declared['target_sample_id'])
            derived=proposal(self.features[rid],digest(target['isi_s']),number(declared['minimum_threshold']),number(declared['maximum_threshold']))
            need(row['proposal']==derived,'proposal_recomputed_from_all_primary_full_frames')
            if derived['threshold'] is None:need(row['state']=='NoMeasuredGap','no_gap_preserved')
            elif row['state']=='BudgetExhausted':
                need(self.source['maximum_global_presentations']<3*self.n,'budget_exhaustion_must_be_real')
            else:
                candidate=self.decisions[rid]['Candidate'];need(len(candidate)==17,'complete_own_candidate_projection')
                passed=all(v['criterion_met'] for v in candidate);need(passed is (row['state']!='CandidateRejected'),'candidate_decision_from_native_spikes')
                if passed:
                    confirmation=self.decisions[rid]['Confirmation'];need(len(confirmation)==17,'complete_own_confirmation_projection')
                    need(all(v['criterion_met'] for v in confirmation) is (row['state']=='Confirmed'),'confirmation_decision_from_fresh_native_spikes')
            results.append(dict(receiver_id=rid,state=row['state'],proposal_sha256=derived['sha256'],threshold=row['current_threshold'],
                characterization_proposal_independently_recomputed=True,
                candidate_projection_read=row['state'] in ('CandidateRejected','ConfirmationFailed','Confirmed'),
                confirmation_projection_read=row['state'] in ('ConfirmationFailed','Confirmed')))
        return dict(complete=True,windows=self.total,receivers=len(self.ids),full_native_samples=self.total*30001*len(self.ids),
            tree_sha256=self.tree_sha,final_receiver_fingerprints=self.latest,recipient_outcomes=results,
            peak_features_retained_instead_of_full_window_history=True,only_declared_threshold_parameter_changed=True,
            independent_Test_performed=False,models_executed=False,full_P8_accepted=False)
