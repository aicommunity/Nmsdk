"""Author exact joint-Cal declarations. This does not train or calculate a model."""
import copy
import json

import p8_common_input_panels as panels

BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/joint-calibration-source-v1/'
KIND='axone_p8_joint_calibration_source'


def build(panel_raw,corpus_raw):
    panels.need(type(panel_raw) is bytes and 0<len(panel_raw)<=1024**2,'cal_panel_bytes')
    panel=json.loads(panel_raw)
    panels.validate(panel,corpus_raw,corpus_bin_commit=panel['corpus']['bin_commit'])
    rows=panels.rows_for_phase(panel,corpus_raw,'calibration')
    corpus=panels.load_corpus(corpus_raw,panel['span_ms'])
    target_ticks={r['id']:corpus['historical_matrix'][r['target_historical_index']]['expected_source_ticks']
        for r in panel['receivers']}
    u=panel['unique_target_classes'];foils=[row['id'] for row in rows[u:]]
    slots={row['id']:i for i,row in enumerate(rows)}
    recipients=[]
    for r in panel['receivers']:
        recipients.append(dict(receiver_id=r['id'],target_sample_id=r['target_id'],
            primary_trial_indices=[slots[r['target_id']]]+list(range(u,u+16)),
            maximum_primary_presentations=51,minimum_threshold=1e-9,maximum_threshold=1.,
            response=dict(anchor='last_stimulus',begin_offset_s=0.,end_offset_s=None,reject_target_outside_window=True)))
    trials=[]
    for row in rows:
        trials.append(dict(sample_id=row['id'],original_row=copy.deepcopy(row),
            isi_s=copy.deepcopy(row['isi_s']),source_ticks=copy.deepcopy(row['expected_source_ticks']),end_tick=30000,
            receiver_labels={r['id']:('target' if row['expected_source_ticks']==target_ticks[r['id']] else 'foil')
                for r in panel['receivers']}))
    return dict(kind=KIND,schema_version=1,id=panel['id'].replace('p8_inputs_','p8_cal_'),
        runtime_execution_allowed=False,full_scientific_case=False,calibration_executed=False,full_P8_accepted=False,
        input_panel=dict(path=panels.PANEL_BASE+panel['id']+'.json',record=panels.raw_record(panel_raw)),
        corpus=copy.deepcopy(panel['corpus']),source=copy.deepcopy(panel['source']),
        frequency_hz=20000,M=4,end_tick=30000,receiver_count=panel['receiver_count'],unique_target_classes=u,
        trials=trials,foil_sample_ids=foils,recipients=recipients,
        phases=['Characterization','Candidate','Confirmation'],maximum_global_presentations=3*(u+16),
        maximum_root_samples=3*(u+16)*30001,maximum_window_native_scalars=16000000,
        maximum_window_native_events=200000,maximum_window_physical_scalars=16000000,
        proposal_algorithm='nonspiking-native-ltz-bracket-v2',response_algorithm='post-anchor-target-whole-window-foil-v1',
        threshold_units='arbitrary_model_units',
        acquisition=dict(one_complete_common_source_window_for_all_receivers=True,
            one_actual_root_calculation_per_tick=True,queue_then_whole_root_reset=True,absolute_clock_rewind_allowed=False,
            full_joint_window_must_be_persisted_before_phase_advance=True,
            stored_observation_sha256_must_match_before_projection=True,
            retained_complete_matrices_at_once=1,retained_joint_windows_at_once=1,
            primary_projection='own_target_then_original_sixteen_Cal_foils',
            other_receivers_targets_in_primary_projection=False,
            threshold_changes_only_between_closed_windows=True,
            per_receiver_negative_outcomes_preserved=True,independent_Test_rows_available=False,
            freeze_export_and_separate_Test_executor_still_required=True))


def validate(value,panel_raw,corpus_raw):
    panels.need(value==build(panel_raw,corpus_raw),'cal_declaration_changed')
    return True


def configuration_set(loader):
    index=json.loads(loader(panels.PANEL_BASE+'index.json'))
    # Do not silently use a prefix of the declared matrix.
    expected={panels.PANEL_BASE+panels.identifier(s,n,p,o)+'.json'
        for s in panels.SPANS for n in panels.RECIPIENTS for p in panels.POLICIES for o in range(8)}
    # The existing index is byte bound by the caller; enumerate the exact
    # Cartesian set so this author never inherits a guessed index field.
    panels.need(index.get('runtime_execution_allowed') is False,'cal_source_index_scope')
    values={}
    corpora={s:loader(panels.corpus_path(s)) for s in panels.SPANS}
    for path in sorted(expected):
        raw=loader(path);panel=json.loads(raw);value=build(raw,corpora[panel['span_ms']])
        values[BASE+value['id']+'.json']=panels.canonical(value)
    return values
