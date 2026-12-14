"""Read frozen P8 Evaluation, preserving valid FP/FN and cold differences.

One full native window at a time. Caller binds original inputs, accepted Cal,
closed source/runtime/claims and sealed inventory. This module never executes
models, chooses thresholds or attests completion of the whole P8 program.
"""
import hashlib
from pathlib import Path, PureWindowsPath
import struct

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import audit_physical,audit_window,identity
from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values,store_report
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import close
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_series import response
from p8_scientific_artifact_reading import Study
from p8_scientific_dense_reading import read_window,same_events
from p8_streaming_calibration_reading import threshold


def need(condition,reason):
    if not condition:raise ValueError('p8_scientific_Evaluation_'+reason)


def groups(source):
    phases=source['phases']
    need([v['purpose'] for v in phases]==['IndependentTest','HistoricalReadout','ColdTargetReplay'],'three_declared_phases')
    return [(phases[0]['purpose'],0,phases[0]['trials']), (phases[1]['purpose'],0,phases[1]['trials'])]+[
        (phases[2]['purpose'],i,[trial]) for i,trial in enumerate(phases[2]['trials'])]


def requests(source,freeze,phase,ordinal):
    selected=[v for v in source['phases'] if v['purpose']==phase];need(len(selected)==1,'known_phase')
    need(type(ordinal) is int and 0<=ordinal<len(selected[0]['trials']),'declared_ordinal')
    trial=selected[0]['trials'][ordinal];result=[]
    for r in freeze['recipients']:
        label='target' if trial['sample_id']==r['target_sample_id'] else 'foil'
        need(trial['receiver_labels'][r['receiver_id']]==label,'external_labels_match_declared_target')
        result.append(dict(receiver_id=r['receiver_id'],run_id=freeze['run_id']+'/'+phase+'/'+r['receiver_id'],
            trial_id='window'+str(ordinal),sample_id=trial['sample_id'],label=label,pattern_isi=trial['isi_s'],
            source_ticks=trial['source_ticks'],frequency_hz=source['frequency_hz'],end_tick=trial['end_tick'],soma_channels=4))
    return result


def metrics(rows):
    need(type(rows) is list and rows,'nonempty_projection')
    counts={key:sum(r['classification']==key for r in rows) for key in ('TP','FN','FP','TN')}
    targets=counts['TP']+counts['FN'];foils=counts['TN']+counts['FP'];outside=sum(r['target_outside'] for r in rows)
    return dict(**counts,windows=len(rows),targets=targets,foils=foils,target_trials_with_outside_spikes=outside,
        correct=counts['TP']+counts['TN'],accuracy=(counts['TP']+counts['TN'])/len(rows),
        sensitivity=counts['TP']/targets if targets else None,specificity=counts['TN']/foils if foils else None,
        criterion_assessed=bool(targets and foils),criterion_satisfied=not(counts['FN'] or counts['FP'] or outside),
        calibration_confirmed_is_separate=True)


def native_waveform(native):
    """Binary64 fingerprint excludes absolute clock and metadata names.

    Equality is measured, not required for reader acceptance. Terminal samples
    are audited separately; this fingerprint covers full native source/soma/LT.
    """
    sha=hashlib.sha256()
    for frame in native['samples']:
        for value in (frame['stimulus'],*frame['soma'],frame['lt_output'],frame['lt_potential']):
            sha.update(struct.pack('>d',value))
    return sha.hexdigest()


def evaluate_window(root,entry,packet,source,freeze,phase,ordinal):
    expected=requests(source,freeze,phase,ordinal);ids=[r['receiver_id'] for r in expected]
    need(type(entry) is dict and set(entry)=={'phase','ordinal','window_reference','traces','capture_complete'} and
        entry['phase']==phase and entry['ordinal']==ordinal and entry['capture_complete'] is True and
        set(entry['traces'])=={'samples','dense'},'complete_declared_window_record')
    need(type(packet) is list and len(packet)==1+len(ids),'complete_packet_roster')
    joint=packet[0];checked=audit_physical(joint,packet[1:],expected)
    need(identity(joint['tree_before'])==freeze['tree_sha256'] and
        digest(joint['bindings'])==freeze['bindings_sha256'],'frozen_tree_and_bindings')
    trace=read_window(root,entry['traces'],ids,expected[0]['source_ticks'],
        native_frames=[v['native']['samples'] for v in packet[1:]])
    same_events(trace['source_events'],joint['source_events']);rows=[]
    for envelope,q,frozen,dense in zip(packet[1:],expected,freeze['recipients'],trace['receivers']):
        physical=envelope['physical'];native=envelope['native'];rid=q['receiver_id']
        need(rid==frozen['receiver_id'] and identity(physical['model_before'],4)==frozen['model_sha256'] and
            physical['model_before']==physical['model_after'] and threshold(physical['model_before'])[0]==frozen['threshold'],
            'full_frozen_receiver_and_actual_threshold')
        need(len(physical['terminal_events'])==4,'all_four_terminal_paths')
        for own,saved in zip(dense['terminal_events'],physical['terminal_events']):same_events(own,saved)
        same_events(dense['neuron_events'],physical['neuron_events'])
        response_spec=next(r for r in source['recipients'] if r['receiver_id']==rid)['response']
        need(response_spec==dict(anchor='last_stimulus',begin_offset_s=0.,end_offset_s=None,reject_target_outside_window=True),
            'published_post_anchor_target_whole_window_foil_criterion')
        scored=response(checked['receivers'][rid],target=q['label']=='target',begin_offset=0.,end_offset=None)
        classification=('TP' if scored['inside'] else 'FN') if scored['target'] else ('FP' if sum(scored[k] for k in ('early','inside','late')) else 'TN')
        rows.append(dict(receiver_id=rid,sample_id=q['sample_id'],label=q['label'],phase=phase,ordinal=ordinal,
            classification=classification,target_outside=scored['target'] and bool(scored['early'] or scored['late']),
            response=scored,native_observation_sha256=digest(native),native_waveform_sha256=native_waveform(native),
            native_spike_onset_ticks=checked['receivers'][rid]['output_onset_ticks'],
            terminal_packet_counts=[len(v) for v in dense['terminal_events']],threshold=frozen['threshold'],
            calibration_state=frozen['calibration_state']))
    return dict(complete=True,phase=phase,ordinal=ordinal,scalars=trace['scalars'],samples=trace['samples'],
        begin=trace['begin'],end=trace['end'],rows=rows,every_native_frame_compared=True,
        source_and_terminal_and_neuron_events_reconstructed=True,
        all_frozen_receiver_and_tree_images_checked=True,potential_units='arbitrary_model_units')


class EvaluationStream:
    def __init__(self,source,freeze):
        need(source['kind']=='axone_p8_independent_evaluation_source' and source['schema_version']==1 and
            source['frequency_hz']==20000 and source['end_tick']==30000 and source['M']==4 and
            source['response_algorithm']=='post-anchor-target-whole-window-foil-v1','original_exact_source_design')
        need(freeze['kind']=='axone_p8_external_evaluation_freeze' and freeze['schema_version']==1,'external_freeze')
        self.source,self.freeze=source,freeze;self.ids=[r['receiver_id'] for r in source['recipients']]
        need(self.ids==[r['receiver_id'] for r in freeze['recipients']] and len(self.ids)==source['receiver_count'] and
            len(set(self.ids))==len(self.ids) and len(source['phases'][2]['trials'])==source['unique_target_classes'],
            'all_frozen_recipients_and_cold_targets')
        for own,frozen in zip(source['recipients'],freeze['recipients']):
            need(own['target_sample_id']==frozen['target_sample_id'],'same_target_assignment')
        self.order=[(phase,first+i,trial) for phase,first,trials in groups(source) for i,trial in enumerate(trials)]
        need(len(self.order)==source['global_evaluation_windows']==264+2*source['unique_target_classes'],'complete_declared_global_inventory')
        self.count=0;self.scalars=0;self.previous_end=None;self.expected_store={};self.rows={rid:[] for rid in self.ids}

    def consume(self,root,store,entry):
        need(self.count<len(self.order),'extra_window')
        phase,ordinal,_=self.order[self.count];ref=entry['window_reference']
        need(ref not in self.expected_store,'no_duplicate_reference')
        storage=audit_window(store,ref,requests=requests(self.source,self.freeze,phase,ordinal),phase=phase,ordinal=ordinal)
        need(storage['calibration_loadable'] is True,'all_native_frames_and_physical_images')
        actual=values(store,ref)
        result=evaluate_window(root,entry,actual,self.source,self.freeze,phase,ordinal)
        if self.previous_end is None or phase=='ColdTargetReplay':need(close(result['begin'],0.),'fresh_import_clock_origin')
        else:need(result['begin']>self.previous_end and close(result['begin'],self.previous_end+1/20000),'whole_root_clock_continuity')
        self.previous_end=result['end'];self.expected_store[ref]=(phase,ordinal);self.count+=1;self.scalars+=result['scalars']
        for row in result['rows']:self.rows[row['receiver_id']].append(row)
        return result

    def report(self,summary,phase,first,trials):
        need(summary['kind']=='axone_arbor_independent_evaluation' and summary['schema_version']==1 and
            summary['run_id']==self.freeze['run_id'] and summary['purpose']==phase and summary['frequency_hz']==20000 and
            summary['first_ordinal']==first and summary['state']=='Finished' and summary['reason']=='' and
            summary['finished'] is summary['complete'] is True,'complete_phase_summary')
        for key in ('declared_global_presentations','requested_global_presentations','actual_global_presentations','completed_global_observations'):
            need(summary[key]==len(trials),'phase_full_counts_'+key)
        for key in ('external_export_and_Cal_archive_verified_by_this_component','training_attested','classification_attested',
                    'dense_trace_persistence_attested_by_this_component','full_P8_accepted'):
            need(summary[key] is False,'no_unearned_component_attestation_'+key)
        need(summary['potentials_in_arbitrary_model_units'] is True,'arbitrary_model_units')
        for key in ('export_manifest_sha256','calibration_report_sha256'):need(summary[key]==self.freeze[key],'same_parent_'+key)
        for key in ('tree_sha256','bindings_sha256','source_model_sha256'):
            need(summary['expected_'+key]==self.freeze[key],'same_frozen_'+key)
        need(len(summary['recipients'])==len(self.ids) and len(summary['journal'])==len(trials),'complete_summary_roster')
        for declared,frozen,saved in zip(self.source['recipients'],self.freeze['recipients'],summary['recipients']):
            if phase=='IndependentTest':primary=[trials[i]['sample_id'] for i in declared['primary_test_trial_indices']]
            elif phase=='HistoricalReadout':primary=[t['sample_id'] for t in trials]
            else:primary=[t['sample_id'] for t in trials if t['sample_id']==frozen['target_sample_id']]
            need(saved==dict(receiver_id=frozen['receiver_id'],target_sample_id=frozen['target_sample_id'],
                expected_model_sha256=frozen['model_sha256'],threshold=frozen['threshold'],
                declared_calibration_state=frozen['calibration_state'],primary_samples=primary),'exact_phase_primary_projection')
        for i,(entry,trial) in enumerate(zip(summary['journal'],trials)):
            ordinal=first+i;ref=[r for r,v in self.expected_store.items() if v==(phase,ordinal)]
            need(len(ref)==1 and entry==dict(purpose=phase,ordinal=ordinal,sample_id=trial['sample_id'],window_reference=ref[0],
                capture_complete=True,observation_sha256=[next(r for r in self.rows[rid] if r['phase']==phase and r['ordinal']==ordinal)
                    ['native_observation_sha256'] for rid in self.ids]),'journal_matches_every_actual_native_observation')

    def finish(self):
        need(self.count==len(self.order),'all_declared_windows_required');recipients=[]
        for declaration,frozen in zip(self.source['recipients'],self.freeze['recipients']):
            rid=frozen['receiver_id'];all_rows=self.rows[rid]
            primary=[r for r in all_rows if r['phase']=='IndependentTest' and r['ordinal'] in declaration['primary_test_trial_indices']]
            historical=[r for r in all_rows if r['phase']=='HistoricalReadout']
            cold=[r for r in all_rows if r['phase']=='ColdTargetReplay' and r['sample_id']==frozen['target_sample_id']]
            target=[r for r in primary if r['label']=='target']
            need(len(primary)==257 and len(target)==len(cold)==1 and len(historical)==8,'complete_own_primary_and_replay_projection')
            need(len([r for r in primary if r['label']=='foil'])==256,'exact_independent_foil_count')
            recipients.append(dict(receiver_id=rid,target_sample_id=frozen['target_sample_id'],threshold=frozen['threshold'],
                calibration_state=frozen['calibration_state'],primary_Test=metrics(primary),historical_readout=metrics(historical),
                cold_target=cold[0],cold_native_waveform_equal_to_primary_target=cold[0]['native_waveform_sha256']==target[0]['native_waveform_sha256'],
                cold_spike_onsets_equal_to_primary_target=cold[0]['native_spike_onset_ticks']==target[0]['native_spike_onset_ticks'],
                cold_is_reproducibility_not_an_independent_training_replica=True,
                other_receivers_positive_Test_windows_excluded=self.source['unique_target_classes']-1))
        return dict(complete=True,windows=self.count,dense_scalars=self.scalars,recipients=recipients,
            all_native_frames_and_dense_scalars_read=True,full_tree_receiver_thresholds_and_bindings_frozen=True,
            every_source_terminal_and_neuron_event_reconstructed=True,per_window_full_source_image_persisted=False,
            source_profile_bound_by_parent_archive_and_closed_native_guard=True,
            source_guard_execution_attested_by_caller=False,models_executed=False,threshold_selected=False,
            Train_or_Cal_acceptance_attested_by_this_reader=False,full_P8_accepted=False)


def audit_final_store(root,report,expected_windows,*,original_root=None):
    """Preserve a transported producer's absolute Store root without rewriting.

    The caller must bind original_root to the closed execution/archive, rather
    than infer authority from the report being checked.
    """
    current=PureWindowsPath(str(Path(root).resolve(strict=True)))
    if original_root is None or PureWindowsPath(original_root)==current:
        return store_report(root,report,expected_windows)
    from p8_peer_store_relocation import audit_relocated_store
    return audit_relocated_store(root,report,expected_windows,original_root=original_root)


def read_case(root,source,freeze,*,original_store_root=None):
    study=Study(root);summary=study.summary;stream=EvaluationStream(source,freeze)
    need(summary['kind']=='axone_p8_post_Cal_evaluation_run' and summary['schema_version']==1 and
        summary['complete'] is True and summary['case_id']==freeze['run_id'] and
        summary['classification_attested'] is summary['scientific_P8_complete'] is False and
        summary['windows']==source['global_evaluation_windows'] and summary['fresh_imports']==1+source['unique_target_classes'] and
        summary['independent_reading_required'] is True,'whole_native_Evaluation_scope')
    need(study.json('input-freeze.json')==freeze,'actual_native_external_freeze')
    manifest=study.json('input-export-manifest.json');need(digest(manifest)==freeze['export_manifest_sha256'],'actual_input_export')
    need(study.json('phase-packet-header.json')==dict(kind='axone_p8_scientific_evaluation_phase_packet',schema_version=1,
        case_id=freeze['run_id'],source_evaluation_record=freeze['source_evaluation_record'],requests=2+source['unique_target_classes'],
        unique_targets=source['unique_target_classes']),'complete_actual_packet_header')
    store=Path(root).parent/'P8ScientificEvaluationStore';wanted={'input-export-manifest.json','input-freeze.json',
        'phase-packet-header.json','observation-store.json.zlib'};phase_groups=groups(source)
    need(len(summary['phase_reports'])==len(phase_groups),'all_phase_reports')
    for n,(phase,first,trials) in enumerate(phase_groups):
        for i,_ in enumerate(trials):
            ordinal=first+i;name=phase+'_'+str(ordinal)+'.json';entry=study.json(name)
            stream.consume(study.root,store,entry);study.accept_frame(entry['traces']['dense'])
            wanted.update((name+'.zlib',entry['traces']['dense']['path']))
        name='phase'+str(n)+'.json';stream.report(study.json(name),phase,first,trials)
        need(summary['phase_reports'][n]==study.named(name),'summary_phase_record');wanted.add(name+'.zlib')
    result=stream.finish();stored=audit_final_store(store,study.json('observation-store.json'),stream.expected_store,
        original_root=original_store_root)
    need(set(study.records)==wanted,'exact_complete_Evaluation_artifact_inventory')
    return dict(**result,rows=stream.rows,store=stored,artifact_bytes=study.remaining_bytes(),native_XML_roundtrip_attested=False)
