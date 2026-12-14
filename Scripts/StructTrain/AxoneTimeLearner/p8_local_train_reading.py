"""Stream complete sequential local Train from actual paired physical windows.

No simulation. Private edits are checked only after the actual next typed image
arrives. Historical P5 qualification requires an explicit legacy report profile;
normal P8 operation always requires the current coordinator/report contracts.
"""
import math
from pathlib import Path

from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_identity,audit_dataset_source
from p8_scientific_parent_reading import PhysicalTrainStream,ordered_paths,scalar
from p8_local_feedback_reading import read_feedback_window
from p8_local_batch_reading import audit_batch
from p8_local_journal_reading import audit_journal


def need(condition,reason):
    if not condition:raise ValueError('p8_local_train_'+reason)


def audit_auxiliary(report,declared,receiver_count,*,legacy=False):
    context=report['feedback_context'];mode=declared['feedback_mode'];teacher=mode=='physical_teacher'
    need(set(context)==({'mode','routes','teacher_normalized_model'} if teacher else {'mode','routes'}) and
        context['mode']==mode and len(context['routes'])==4,'exact_local_auxiliary_roster')
    for image in context['routes']:
        nodes=audit_identity(image);model=image['model']
        need(set(nodes)=={'$'} and nodes['$']['class']=='NAxoneDelay' and nodes['$']['frequency_hz']=='20000' and
            nodes['$']['child_order']==[] and scalar(nodes['$'],'DelayTime')==.002 and
            model['stimulus_ports']==[dict(id='feedback_origin',type='matrix_binary64')] and
            model['bindings']==[dict(target='$:Input',source='feedback_origin',slot='0',kind='stimulus_port')],
            'typed_feedback_route_is_only_declared_40tick_FIFO')
    if teacher:
        model=context['teacher_normalized_model'];nodes={n['path']:n for n in model['nodes']}
        need(set(nodes)=={'$','$.Generator1'} and model['schema_version']==1 and
            len(nodes)==len(model['nodes']) and nodes['$']['child_order']==['Generator1'] and
            'Frequency' not in nodes['$.Generator1']['parameters'] and 'Delay' not in nodes['$.Generator1']['parameters'],
            'only_declared_teacher_one_shot_controls_normalized')
        audit_dataset_source(nodes,dict(dataset_class='NDatasetMatrix'),dict(generator_class='NPulseGeneratorTransit',
            frequency_hz=20000,amplitude=1.,pulse_length=.001,frequency_deviation=0.,
            use_transit_signal=False,use_pattern_output=False),[declared['teacher_first_isi_s']])
        # ModelIdentity serializes ptParameter, not ptPubState. Runtime modes
        # StateGeneration/ResetDelay are checked by Native TeacherControls;
        # their actual delivered pulse is independently read from the trace.
        need(all(key not in nodes['$']['parameters'] for key in ('StateGeneration','ResetDelay','TimeGeneration')),
            'dynamic_teacher_state_not_fabricated_as_static_parameters')
        for key,value in (('Iteration','0'),):
            parameter=nodes['$']['parameters'][key]
            need(parameter['binding'] is False and parameter['data']==dict(type='signed_integer',value=value),'teacher_single_packet_controls')
        for key in ('LoopSamples','AdvanceSampleAfterBurst'):
            parameter=nodes['$']['parameters'][key]
            need(parameter['binding'] is False and parameter['data']==dict(type='boolean',value=False),'teacher_no_repeated_packets')
        need(scalar(nodes['$'],'Delay')>30002/20000,'teacher_repeat_outside_complete_window')
    checks=report['feedback_identity_checks']
    need(checks['mode'] in ('revision_observers','full_reference') and checks['every_sample_checked'] is
        checks['forced_full_boundary_checks'] is True,'native_auxiliary_identity_checks_declared')
    if not legacy:
        need(report['retained_receiver_count']==receiver_count-1 and report['retained_receivers_checked_every_sample'] is True and
            type(report['physical_feedback_cohort_admission_used']) is bool,'current_retained_receiver_scope')
    return dict(complete=True,typed_routes=4,teacher_normalized_image_checked=teacher,
        every_tick_FIFO_and_origin_still_requires_paired_data=True,native_identity_checks_are_native_attestations=True,
        teacher_runtime_state_independently_present_in_static_image=False,
        auxiliary_dynamic_lifetimes_independently_replayed=False)


class LocalTrainStream(PhysicalTrainStream):
    method_names=frozenset({'teacher_plastic','teacher_frozen','activity_plastic','activity_frozen'})

    def __init__(self,condition,initial,output,session_reports,*,report_schema_profile='current_sequential_v1',
                 capture_metadata_profile='current_P8_full_native_events_v1'):
        super().__init__(condition,initial,output,capture_metadata_profile=capture_metadata_profile)
        need(report_schema_profile in ('current_sequential_v1','legacy_P5_without_peer_transitions_v1') and
            set(session_reports)==set(self.ids),'explicit_local_reports_and_profile')
        self.reports=session_reports;self.profile=report_schema_profile;self.pending=None
        need((capture_metadata_profile=='legacy_P5_dense_events_only_v1') is
            (report_schema_profile=='legacy_P5_without_peer_transitions_v1'),'paired_explicit_legacy_report_and_capture_contracts')
        self.parameters={};self.local_captures={rid:[] for rid in self.ids};self.feedback={rid:[] for rid in self.ids}
        self.batches={rid:[] for rid in self.ids};self.auxiliary={};self.unrecorded=0
        parameters=condition['training_binding']['physical_and_algorithm_parameters']
        for target in self.targets:
            rid=target['receiver_id'];mode='physical_teacher' if condition['training_binding']['method'].startswith('teacher_') else 'receiver_activity'
            declared=dict(learning_presentations=target['learning_presentations'],maximum_presentations=target['maximum_presentations'],
                initial_delay_ticks=parameters['initial_delay_ticks'],source_isi_s=target['original_row']['isi_s'],
                teacher_first_isi_s=target['teacher_first_isi_s'],rules=[parameters['rule']]*4,
                plasticity_enabled=target['plasticity_enabled'],feedback_mode=mode,tolerances=parameters['tolerances'])
            self.parameters[rid]=declared
            self.auxiliary[rid]=audit_auxiliary(session_reports[rid],declared,len(self.ids),legacy=self.profile!='current_sequential_v1')
        self.latent={rid:list(map(float,self.parameters[rid]['initial_delay_ticks'])) for rid in self.ids}

    def consume(self,root,value):
        need(set(value['traces'])=={'samples','dense','feedback'},'both_actual_local_streams_required')
        ordinal=len(self.sequence);checked=super().consume(root,value);rid=value['receiver_id'];base=self.captures[rid][-1]
        ticks=[math.floor(v*20000) for v in base['delays']]
        current=dict(base,capture_complete=value['capture_complete'],before_ticks=ticks,after_ticks=list(ticks))
        if self.pending is not None:
            previous,edit,increments,old_rid=self.pending
            need(old_rid==rid,'local_learning_batch_must_close_before_receiver_switch')
            previous['after_ticks']=ticks
            result=audit_batch(edit,increments_s=increments,before_ticks=previous['before_ticks'],after_ticks=ticks,
                latent_ticks=self.latent[rid],epoch=previous['epoch'],before_revision=previous['revision'],after_revision=current['revision'],
                plasticity_enabled=self.parameters[rid]['plasticity_enabled'],learning_presentation=len(self.batches[rid])+1)
            self.latent[rid]=result['latent_ticks'];self.batches[rid].append(result);self.pending=None
        local_index=len(self.local_captures[rid]);report=self.reports[rid];declared=self.parameters[rid]
        journal=report['journal'];plastic=base['purpose']=='LocalPlasticity';missing=local_index>=len(journal)
        if missing:
            need(report['state']=='InvalidObservation' and not base['packet_preserved'] and
                report['reason']=='axone_local_complete_physical_packet_required','only_original_terminal_packet_failure_may_lack_journal')
        else:
            event=journal[local_index]
            need((event['run_id'],event['trial_id'])==base['trial'] and event['purpose']==base['purpose'],'actual_local_journal_window_before_feedback')
        events=None if missing and plastic else ([] if missing else journal[local_index]['local_events'])
        first=declared['teacher_first_isi_s'];start=math.ceil(first*20000)
        teacher=dict(rising=[start],falling=[start+20]) if declared['feedback_mode']=='physical_teacher' else None
        feedback=read_feedback_window(root,value['traces'],self.ids,rid,mode=declared['feedback_mode'],teacher_events=teacher,
            rules=declared['rules'],event_journal=events,plastic_phase=plastic,feedback_delay_ticks=40,
            allow_unrecorded_terminal_events=events is None)
        self.unrecorded+=int(events is None);self.feedback[rid].append(feedback);self.local_captures[rid].append(current)
        if plastic and not missing:
            need(len(self.batches[rid])<len(report['edit_journal']),'recorded_batch_for_each_completed_local_presentation')
            self.pending=(current,report['edit_journal'][len(self.batches[rid])],feedback['increments_s'],rid)
        projection=self.output/('train'+str(ordinal)+'-actor.csv')
        need(projection.parent.resolve()==self.output.resolve() and projection.is_file() and
            not projection.is_symlink() and not projection.is_junction(),'own_closed_transient_projection')
        projection.unlink()
        return checked

    def finish_session(self,rid):
        need(rid in self.ids and self.pending is None,'all_actual_delay_batches_closed')
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        result=audit_journal(self.reports[rid],self.local_captures[rid],ordered_paths(self.ids,rid),self.parameters[rid],
            digest(self.parameters[rid]['source_isi_s']),schema_profile=self.profile)
        need(len(self.batches[rid])==result['learning_presentations'] and len(self.feedback[rid])==result['windows'],
            'every_actual_window_and_learning_batch_read')
        return dict(receiver_id=rid,**result,feedback_windows=len(self.feedback[rid]),
            paired_scalars=sum(v['dense_scalars']+v['feedback_scalars'] for v in self.feedback[rid]),
            measured_local_events=sum(v['local_events'] for v in self.feedback[rid]),batch_readings=len(self.batches[rid]),
            typed_auxiliary=self.auxiliary[rid],all_actual_local_windows_feedback_batches_and_journal_read=True,
            original_missing_terminal_journals=sum(not v['recorded_local_journal_attested'] for v in self.feedback[rid]),
            derived_actor_projections_retained=False)

    def finish(self,report):
        need(self.profile=='current_sequential_v1' and report['kind']=='axone_arbor_local_sequential_training' and
            report['schema_version']==1 and report['phase']=='Complete' and report['sessions_complete'] is True and
            report['recovery_required'] is False and report['reason']==report['stop_reason']=='' and
            report['completed_receivers']==report['receiver_count']==len(self.ids) and report['temporary_helpers_remaining']==0 and
            report['interleaved'] is report['shared_plasticity'] is report['old_certificates_transferred'] is
            report['classification_evaluated'] is False and report['physical_steps_performed_by_coordinator']==0 and
            report['fresh_joint_evaluation_required'] is True and [r['receiver_id'] for r in report['receivers']]==self.ids,
            'closed_current_sequential_local_coordinator')
        results=[]
        for rid,row in zip(self.ids,report['receivers']):
            need(row['training_at_closed_session']==self.reports[rid] and row['fresh_joint_evaluation_required'] is True and
                row['classifier_accepted'] is False and row['cleanup']==dict(retained_physics_verified=True,
                retained_lifetimes_verified=True,clock_advanced=False,root_reset_performed=False),'native_cleanup_contract')
            captures=self.local_captures[rid]
            need(row['presentations']==[dict(trial_id=c['trial'][1],purpose=c['purpose'],capture_complete=True,
                packet_preserved=c['packet_preserved'],observation_valid=c['valid']) for c in captures],'whole_local_coordinator_window_journal')
            results.append(self.finish_session(rid))
        return dict(complete=True,windows=len(self.sequence),dense_scalars=self.scalars,receiver_outcomes=results,
            terminal_packet_counts=self.terminal_packets,normalization_changes_allowed=False,independent_Test_performed=False,
            native_cleanup_reports_checked=True,retained_physics_after_cleanup_still_requires_fresh_joint_and_archive=True,
            native_dynamic_lifetime_or_clock_attestations_independently_replayed=False)
