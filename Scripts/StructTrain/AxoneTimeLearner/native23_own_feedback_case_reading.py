"""Read the three frozen Native23 own-feedback cases from physical observations.

The caller must verify every file against the sealed archive and separately
bind runtime, closed process, JUnit and quantity. This module never runs models.
Prepared/attachment archives are required members, with hash-only scope here.
"""
import copy
import csv
import math
from pathlib import Path
import struct

from own_feedback_trace_reading import audit_trace, audit_rule, audit_edit, close, number, onsets
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

CASES = {
    'ReceiverDrivenFeedbackNeedsNoTeacherRoster': (2, False),
    'ActiveReceiverFeedbackCausesPhysicalDelayUpdatesWithoutTeacher': (1, True),
    'TwoActiveReceiversKeepTheirOwnMeasuredFeedbackAndUpdates': (2, True),
}
MEMBRANES = ('Dendrite1_1', 'Dendrite2_1', 'Soma1', 'Soma2')
RULE = dict(trace_time_constant_s=.02, learning_rate_s=.005, desired_lead_s=.001,
            declared_feedback_latency_s=.002)
PURPOSES = ['CapturingReferences']*2+['LocalPlasticity']*2+['FinalVerification']*2


def need(value, reason):
    if not value:
        raise ValueError('native23_own_'+reason)


def scalar(parameter):
    need(parameter['binding'] is False and parameter['data']['type'] == 'binary64', 'typed_scalar')
    raw = parameter['data']['value']
    need(type(raw) is str and len(raw) == 16, 'binary64_bits')
    return number(struct.unpack('>d', bytes.fromhex(raw))[0])


def model(snapshot):
    need(snapshot['valid'] is True and snapshot['diagnostics'] == [] and
         snapshot['sha256'] == digest(snapshot['model']), 'physical_snapshot')
    nodes = snapshot['model']['nodes']
    need(type(nodes) is list and nodes and len(nodes) == len({n['path'] for n in nodes}), 'physical_nodes')
    return {n['path']: n for n in nodes}


def receiver_profile(snapshot, active):
    nodes = model(snapshot)
    need(scalar(nodes['$.LTZone']['parameters']['Threshold']) == (.0035 if active else 1.), 'actual_threshold_profile')
    for path in MEMBRANES:
        need(scalar(nodes['$.'+path]['parameters']['FeedbackGain']) == (.02 if active else 2.), 'actual_gain_profile')


def declared_paths(rid, joint=False):
    ports = ['first','last'] if rid == 'r1' else ['Train2_first','Train2_last']
    if joint:
        return [dict(id='path'+str(i),membrane='Dendrite'+str(i+1)+'_1',port=port,
                     soma='Soma'+str(i+1),source_endpoint='section_output') for i,port in enumerate(ports)]
    return [dict(id='axon_'+port,bank='Dendrite'+str(i+1)+'_1',port=port,soma='Soma'+str(i+1))
            for i,port in enumerate(ports)]


def joint_receiver_projection(snapshot, rid):
    """Reconcile only declared boundary names, leaving original bytes/hashes intact."""
    model(snapshot)
    mapping = {old['id']:new['id'] for old,new in zip(declared_paths(rid),declared_paths(rid,True))}
    value = copy.deepcopy(snapshot['model'])
    need([p['id'] for p in value['stimulus_ports']] == list(mapping), 'training_boundary_roster')
    seen = set()
    for binding in value['bindings']:
        if binding['source'] in mapping:
            seen.add(binding['source']);binding['source'] = mapping[binding['source']]
    need(seen == set(mapping), 'complete_boundary_binding_relabel')
    for port in value['stimulus_ports']:port['id'] = mapping[port['id']]
    return value


def delay_paths(count):
    return {rid: [prefix+'First.Delay1', prefix+'Last.Delay1']
            for rid,prefix in [('r1','$.')]+([('r2','$.Train2_')] if count == 2 else [])}


def delay_blueprint(baseline, ticks, delay_values=None):
    value = copy.deepcopy(baseline['model'])
    paths = delay_paths(len(ticks))
    nodes = {n['path']: n for n in value['nodes']}
    expected = {}
    for rid, pair in paths.items():
        for path, tick in zip(pair,ticks[rid]):
            expected[path] = tick
            expected[path[:-1]+'2'] = 4
    actual = {name for name,node in nodes.items() if 'DelayTime' in node['parameters']}
    need(actual == set(expected), 'complete_delay_node_roster')
    if delay_values is not None:
        need(set(delay_values) == actual, 'native_delay_value_roster')
    for name,tick in expected.items():
        p = nodes[name]['parameters']['DelayTime']
        scalar(p)
        seconds = tick/2000. if delay_values is None else number(delay_values[name])
        if delay_values is not None:
            need(math.floor(seconds*2000.) == tick, 'native_delay_value_tick')
        p['data']['value'] = struct.pack('>d',seconds).hex()
    return value


def initial_delay_values(baseline, ticks):
    model(baseline)
    need(baseline['model'] == delay_blueprint(baseline, ticks), 'declared_initial_delay_bits')
    return {node['path']: scalar(node['parameters']['DelayTime'])
            for node in baseline['model']['nodes'] if 'DelayTime' in node['parameters']}


def advance_native_delays(values, rid, after_ticks, count):
    """Exactly reproduce CommitProposedDelays, retaining unchanged binary64 bits."""
    need(type(after_ticks) is list and len(after_ticks) == 2 and
         all(type(tick) is int and 1 <= tick <= 1200 for tick in after_ticks), 'native_delay_candidate')
    result = dict(values)
    for path, tick in zip(delay_paths(count)[rid], after_ticks):
        current = number(result[path])
        if math.floor(current*2000.) != tick:
            result[path] = math.nextafter(tick/2000., math.inf)
        need(math.floor(result[path]*2000.) == tick, 'native_delay_candidate_readback')
    return result


def audit_tree(snapshot, baseline, ticks, delay_values=None):
    model(snapshot)
    need(snapshot['model'] == delay_blueprint(baseline,ticks,delay_values), 'physical_tree_readback_or_unowned_change')


def source_profile(identity):
    need(identity['kind'] == 'axone_external_probe_model' and identity['schema_version'] == 1 and
         identity['frequency_hz'] == 2000, 'physical_probe_identity')
    nodes = identity['source']['nodes']
    need(len(nodes) == 1 and nodes[0]['path'] == '$' and nodes[0]['class'] == 'NPulseGeneratorTransit' and
         nodes[0]['frequency_hz'] == '2000', 'ordinary_single_generator')
    p = nodes[0]['parameters']
    for name,value in (('Amplitude',1.),('PulseLength',.001),('FrequencyDeviation',0.)):
        need(scalar(p[name]) == value, 'ordinary_generator_parameters')
    for name in ('UseTransitSignal','UsePatternOutput'):
        need(p[name]['binding'] is False and p[name]['data'] == dict(type='boolean',value=False),
             'ordinary_generator_mode')


def pulses(rows, column, threshold=.5):
    events, tick = [], 0
    while tick < len(rows):
        if rows[tick][column] <= threshold:
            tick += 1
            continue
        begin = tick
        while tick < len(rows) and rows[tick][column] > threshold:
            tick += 1
        events.append(dict(onset_tick=begin,end_tick=tick,peak=max(row[column] for row in rows[begin:tick]),
                           right_censored=tick == len(rows)))
    return events


def rows_check(rows, columns):
    need(type(rows) is list and len(rows) == 601, 'complete_601_sample_window')
    for tick,row in enumerate(rows):
        need(type(row) is list and len(row) == columns and
             all(type(v) in (int,float) and math.isfinite(v) for v in row), 'raw_columns_and_finite_values')
        need(row[0] == tick and abs(row[1]-tick/2000.) <= 1e-12, 'raw_sample_clock')


def read_rows(path, columns):
    path = Path(path)
    need(0 < path.stat().st_size <= 1024**2, 'bounded_csv')
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows = []
        for raw in csv.reader(stream):
            need(len(rows) < 601 and len(raw) == columns, 'bounded_csv_shape')
            rows.append([float(v) for v in raw])
    rows_check(rows,columns)
    return rows


def audit_profile_document(value, ids, active):
    need(value['kind'] == 'axone_receiver_activity_engineering_control' and value['schema_version'] == 1 and
         value['active_control'] is active and value['potential_units'] == 'arbitrary_model_units' and
         value['frequency_hz'] == 2000 and value['end_tick'] == 600 and value['source_M'] == 2 and
         value['teacher_added'] is False and value['whole_burst_criterion_changed'] is False and
         value['full_P8_accepted'] is False, 'control_profile_document')
    need([r['receiver_id'] for r in value['physical_profiles']] == ids, 'control_profile_roster')
    for row in value['physical_profiles']:
        need(row['threshold'] == (.0035 if active else 1.) and
             row['membrane_feedback_gains'] == [dict(path=p,value=.02 if active else 2.) for p in MEMBRANES],
             'control_profile_values')


def audit_joint(rows, value, ids, packet, active, baseline, ticks, receiver_images, delay_values=None):
    rows_check(rows,3+6*len(ids))
    need(value['kind'] == 'axone_arbor_readout_check' and value['schema_version'] == 1 and
         value['capture_complete'] is True and value['samples'] == 601 and value['reasons'] == [] and
         value['training_performed'] is False and value['classification_attested'] is False, 'joint_complete_readout')
    stimulus = value['stimulus']
    expected = [20,180 if packet == 0 else 160]
    need(stimulus['run_id'] == 'own_feedback_control_joint' and stimulus['trial_id'] == 'packet_'+str(packet) and
         stimulus['frequency_hz'] == 2000 and stimulus['end_tick'] == 600 and stimulus['maximum_samples'] == 200001 and
         stimulus['source_isi_s'] == [.01,.08 if packet == 0 else .07] and
         stimulus['expected_source_ticks'] == expected and stimulus['amplitude'] == 1. and
         stimulus['pulse_width_s'] == .001 and stimulus['begin_s'] == 0. and stimulus['end_s'] == .3,
         'joint_declared_packet_and_clock')
    need(onsets(rows,2) == expected and value['source_events'] == pulses(rows,2), 'joint_actual_source_events')
    need(value['tree_before'] == value['tree_after'], 'joint_tree_changed_during_window')
    audit_tree(value['tree_before'],baseline,ticks,delay_values)
    bindings = value['bindings']
    need(bindings['dataset'] == 'DatasetMatrix' and bindings['tree'] == 'Axon' and
         [r['id'] for r in bindings['receivers']] == ids, 'joint_physical_binding_roster')
    for rid,binding in zip(ids,bindings['receivers']):
        need(binding['receiver'] == ('Neuron' if rid == 'r1' else 'TrainingReceiver2') and
             binding['paths'] == declared_paths(rid,True), 'joint_declared_physical_endpoints')
    need([r['id'] for r in value['receivers']] == ids, 'joint_receiver_roster')
    for index,row in enumerate(value['receivers']):
        need(row['model_before'] == row['model_after'], 'joint_receiver_image_changed')
        receiver_profile(row['model_before'],active)
        need(row['model_before']['model'] == joint_receiver_projection(receiver_images[ids[index]],ids[index]),
             'joint_physical_receiver_projection')
        first = 3+6*index
        need(row['terminal_events'] == [pulses(rows,first),pulses(rows,first+1)] and
             row['neuron_events'] == pulses(rows,first+5), 'joint_all_receiver_events')
    return dict(samples=601,maximum_sample_budget=200001,packet_receiver_id=ids[packet],all_receivers_read=True,
                physical_images_unchanged=True,declared_boundary_name_projection_checked=True)


def audit_case(case_name, file_names, load_json, load_csv, *, native_delay_rounding=False):
    need(case_name in CASES and callable(load_json) and callable(load_csv), 'declared_case')
    need(type(native_delay_rounding) is bool, 'native_delay_rounding_mode')
    count,active = CASES[case_name]
    ids = ['r'+str(i+1) for i in range(count)]
    names = set(file_names)
    expected = {'prepared-archive.json','receiver-activity-control.json','interleaved-training.json'}
    expected.update('interleaved_window'+str(i)+suffix for i in range(6*count) for suffix in ('.json','.csv'))
    expected.update('interleaved_joint'+str(i)+suffix for i in range(count) for suffix in ('.json','.csv'))
    if count == 2:
        expected.update(('binding-attach2-before-archive.json','binding-attach2-after-archive.json','binding-attach2-report.json'))
    need(len(names) == len(file_names) and names == expected, 'complete_case_member_roster')
    audit_profile_document(load_json('receiver-activity-control.json'),ids,active)
    report = load_json('interleaved-training.json')
    need(report['kind'] == 'axone_arbor_interleaved_training' and report['schema_version'] == 1 and
         report['run_id'] == 'own_feedback_control' and report['phase'] == 'Complete' and
         report['training_complete'] is True and report['fresh_joint_pattern_readouts_complete'] is True and
         report['original_reference_barrier_complete'] is True and report['training_helpers_removed'] is True and
         report['receiver_training_count'] == report['all_physical_receivers'] == report['initialized_sessions'] == count,
         'completed_training_and_passive_barrier')
    for flag in ('recovery_required','sessions_restarted','references_recaptured','source_packet_split',
                 'shared_plasticity','classifier_accepted','full_P8_accepted'):
        need(report[flag] is False,'forbidden_training_claim_or_restart')
    need(report['physical_steps_performed_by_coordinator'] == 0 and
         report['independent_Cal_Test_required'] is True and report['closed_training_cohort']['sessions'] == [],
         'training_scope_and_after_detach_journals')
    sessions = report['cohort']['sessions']
    need(len(sessions) == count and [r['receiver_id'] for r in sessions] == ids and
         all(r['stage'] == 'before_detach' for r in sessions), 'closed_session_roster')
    attachments = report['cohort']['feedback_attachments']
    need(len(attachments) == count and all(r['mode'] == 'receiver_activity' and r['teacher_added'] is False for r in attachments),
         'no_teacher_roster')
    training = {row['receiver_id']:row['training'] for row in sessions}
    for rid,value in training.items():
        need(value['kind'] == 'axone_local_training_attempt' and value['run_id'] == 'own_feedback_control_'+rid and
             value['actual_presentations'] == value['complete_physical_windows'] == 6 and
             type(value['completed_observations']) is int and 0 <= value['completed_observations'] <= 6 and
             value['frequency_hz'] == 2000 and value['window_end_tick'] == 600 and value['maximum_delay_ticks'] == 1200 and
             value['source_isi_s'] == [.01,.08 if rid == 'r1' else .07] and value['plasticity_enabled'] is True and
             value['feedback_context']['mode'] == 'receiver_activity' and 'teacher_normalized_model' not in value['feedback_context'] and
             value['feedback_event_threshold'] == .5 and value['rules'] == [RULE,RULE] and
             len(value['journal']) == 6 and len(value['edit_journal']) == 2 and
             value['classification_evaluated'] is False, 'declared_session')
    need(len(report['presentations']) == 6*count and len(report['private_steps']) == 2*count and
         len(report['joint_readouts']) == count, 'global_window_and_step_counts')
    ticks = {rid:[4 if rid == 'r1' else 14,4] for rid in ids}
    latent = {rid:list(map(float,value)) for rid,value in ticks.items()}
    epochs = {rid:0 for rid in ids};local = {rid:0 for rid in ids};serial = {rid:0 for rid in ids}
    peer_serial = {rid:0 for rid in ids};revisions = {};descriptors = {};images = {};baseline = None
    delay_values = None
    measured = {rid:dict(origins=0,delivered=[0,0],feedback_edges=0,nonzero_proposal=False,changed=0,
                        native_reported_valid_windows=0) for rid in ids}
    step_index = 0;open_actor = None;open_size = 0;step_edit = None
    for ordinal,presentation in enumerate(report['presentations']):
        rid = presentation['receiver_id'];need(rid in ids,'unknown_actor')
        index = serial[rid];need(index < 6 and presentation['purpose'] == PURPOSES[index], 'per_receiver_phase_order')
        need(presentation['before_reference_barrier'] is (ordinal < 2*count) and
             ((ordinal < 2*count) == (presentation['purpose'] == 'CapturingReferences')), 'original_reference_barrier')
        need(presentation['capture_complete'] is True and presentation['packet_preserved'] is True, 'whole_physical_window')
        if open_actor is not None:need(rid == open_actor,'private_step_interleaved_with_peer')
        stem = 'interleaved_window'+str(ordinal)
        rows = load_csv(stem+'.csv');value = load_json(stem+'.json')
        journal = training[rid]['journal'][index]
        purpose = PURPOSES[index]
        need(journal['purpose'] == purpose and journal['raw_complete'] is True and
             (journal['run_id'],journal['trial_id']) == (presentation['run_id'],presentation['trial_id']), 'journal_global_binding')
        need(value['kind'] == 'axone_external_probe_check' and value['schema_version'] == 1 and
             value['capture_complete'] is True and value['packet_preserved'] is True, 'physical_probe_document')
        tree,receiver = value['tree_model_identity'],value['receiver_model_identity']
        model(tree);receiver_profile(receiver,active)
        if baseline is None:
            baseline = tree
            if native_delay_rounding:delay_values = initial_delay_values(baseline,ticks)
        audit_tree(tree,baseline,ticks,delay_values)
        if rid in images:need(receiver == images[rid],'frozen_receiving_bank_changed')
        else:images[rid] = receiver
        identity = value['identity'];source_profile(identity)
        need(identity['paths'] == declared_paths(rid), 'training_declared_physical_endpoints')
        need(identity['tree_sha256'] == tree['sha256'] and identity['receiver_sha256'] == receiver['sha256'], 'identity_image_binding')
        revision = digest(identity)
        if rid in revisions:need(revision == revisions[rid],'unadopted_or_foreign_model_revision')
        descriptors[rid] = identity;revisions[rid] = revision
        evidence = value['evidence'];prepared = evidence['prepared'];observation = evidence['observation']
        spec = observation['specification']
        need(prepared['routing'] == 'axone_full_burst' and prepared['selected_input_index'] is None and
             prepared['base_model_revision'] == prepared['effective_model_revision'] == evidence['current_base_revision'] ==
                 journal['model_revision'] == revision and prepared['model_epoch'] == journal['epoch'] == epochs[rid],
             'native_prepared_physical_revision')
        need((spec['run_id'],spec['trial_id']) == (journal['run_id'],journal['trial_id']) and
             observation['sample_count'] == 601 and observation['complete'] is True and
             observation['valid'] is journal['somatic_assignment_valid'] is presentation['observation_valid'],
             'native_observation_binding')
        trace = audit_trace(rows,count,ids.index(rid),[20,180 if rid == 'r1' else 160],4,.5)
        need(value['source_onset_ticks'] == trace['source_onset_ticks'] and
             value['terminal_onset_ticks'] == trace['terminal_onset_ticks'], 'raw_probe_events')
        m = measured[rid];m['origins'] += len(trace['origin_onset_ticks'])
        m['native_reported_valid_windows'] += int(observation['valid'])
        for path in range(2):m['delivered'][path] += len(trace['delivered_onset_ticks'][path])
        if purpose == 'LocalPlasticity':
            need(open_actor is None,'learning_started_inside_step')
            open_actor,open_size = rid,0
            replay = audit_rule(rows,count,journal,training[rid]['rules'],.5)
            edit = training[rid]['edit_journal'][local[rid]]
            need(edit['learning_presentation'] == local[rid]+1 and edit['before_epoch'] == epochs[rid] and
                 edit['before_revision'] == revision,'edit_learning_boundary')
            checked = audit_edit(edit,replay['increments_s'],ticks[rid],latent[rid],1200)
            need(edit['before_latent_ticks'] == latent[rid], 'fractional_history_changed_before_edit')
            if native_delay_rounding:
                delay_values = advance_native_delays(delay_values,rid,checked['after_ticks'],count)
            local[rid] += 1;ticks[rid] = checked['after_ticks'];latent[rid] = list(edit['latent_ticks'])
            epochs[rid] += int(checked['changed'])
            after_descriptor = copy.deepcopy(identity);after_descriptor['tree_sha256'] = digest(delay_blueprint(baseline,ticks,delay_values))
            revisions[rid] = digest(after_descriptor)
            need(edit['resulting_revision'] == revisions[rid], 'physical_edit_resulting_revision')
            m['changed'] += int(checked['changed']);m['nonzero_proposal'] |= replay['increments_s'][0] != 0.
            m['feedback_edges'] += sum(int(e['feedback_edge']) for e in journal['local_events'])
            step_edit = checked
        else:need(journal['local_events'] == [],'plasticity_outside_learning_window')
        serial[rid] += 1
        if open_actor is not None:
            open_size += 1
            if (local[rid] == 1 and open_size == 1) or (local[rid] == 2 and open_size == 3):
                step = report['private_steps'][step_index];step_index += 1
                need(step['receiver_id'] == rid and step['step_serial'] == str(step_index) and
                     step['actual_actor_presentations'] == open_size and step['peer_transitions_applied'] == count-1 and
                     step['tree_changed'] is step_edit['changed'] and step['receiving_bank_changed'] is False and
                     step['whole_retained_context_verified'] is True, 'private_step_physical_accounting')
                for flag in ('fractional_delays_reinitialized','peer_algorithms_restarted','references_recaptured',
                             'shared_edit_authorized','source_packet_split'):
                    need(step[flag] is False,'private_step_restarted_or_shared')
                for peer in ids:
                    if peer == rid:continue
                    transition = training[peer]['peer_transitions'][peer_serial[peer]];peer_serial[peer] += 1
                    need(transition['before_revision'] == revisions[peer] and transition['own_epoch'] == epochs[peer] and
                         transition['local_epochs'] == local[peer] and transition['latent_ticks'] == latent[peer] and
                         all(transition[f] is False for f in ('references_recaptured','learning_restarted','certificate_rewritten')),
                         'peer_algorithm_history_changed')
                    descriptor = copy.deepcopy(descriptors[peer]);descriptor['tree_sha256'] = digest(delay_blueprint(baseline,ticks,delay_values))
                    revisions[peer] = digest(descriptor)
                    need(transition['after_revision'] == revisions[peer],'peer_physical_revision')
                open_actor = None
    need(open_actor is None and step_index == 2*count and all(serial[r] == 6 and local[r] == 2 for r in ids),
         'complete_private_training')
    for rid in ids:
        need(peer_serial[rid] == len(training[rid]['peer_transitions']) == 2*(count-1), 'complete_peer_transitions')
        need(training[rid]['completed_observations'] == measured[rid]['native_reported_valid_windows'] and
             training[rid]['current_model_revision'] == revisions[rid] and training[rid]['model_epoch'] == epochs[rid],
             'final_session_observation_and_revision_accounting')
    need([r['receiver_id'] for r in report['receiver_activity_events']] == ids,'measured_activity_roster')
    for row in report['receiver_activity_events']:
        m = measured[row['receiver_id']]
        need(row['origin_events'] == m['origins'] and row['delivered_events'] == m['delivered'], 'reported_activity_counts')
    joint = []
    for packet,rid in enumerate(ids):
        row = report['joint_readouts'][packet]
        need(row['packet_receiver_id'] == rid and row['run_id'] == 'own_feedback_control_joint' and
             row['trial_id'] == 'packet_'+str(packet) and row['samples'] == 601 and row['observed_receivers'] == count and
             row['capture_complete'] is True and row['classifier_accepted'] is False, 'fresh_joint_report')
        stem = 'interleaved_joint'+str(packet)
        joint.append(audit_joint(load_csv(stem+'.csv'),load_json(stem+'.json'),ids,packet,active,baseline,ticks,images,delay_values))
    conditions = {rid: (m['native_reported_valid_windows'] == 6 and m['origins'] > 0 and m['feedback_edges'] > 0 and m['nonzero_proposal'] and m['changed'] > 0)
                  if active else (m['native_reported_valid_windows'] == 6 and m['origins'] == m['feedback_edges'] == m['changed'] == 0 and not m['nonzero_proposal'])
                  for rid,m in measured.items()}
    result = dict(complete=True,case=case_name,receivers=count,active_control=active,
                physical_training_windows=6*count,fresh_joint_windows=count,samples_read=7*count*601,
                measured=measured,measured_control_expectations=conditions,
                all_control_expectations_met=all(conditions.values()),
                final_delay_ticks=ticks,final_latent_ticks=latent,physical_edits_and_peer_transitions_checked=True,
                prepared_and_attachment_archive_content_scope='caller_sealed_hash_only',
                somatic_assignment_algorithm_independently_recomputed=False,classification_evaluated=False,
                models_executed_by_reader=False,full_P8_accepted=False)
    if native_delay_rounding:
        result['exact_native_delay_bits_checked'] = True
        result['final_delay_parameter_binary64'] = {
            path: struct.pack('>d', seconds).hex() for path, seconds in delay_values.items()}
    return result
