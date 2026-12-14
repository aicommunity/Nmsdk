"""Source-only common-source P8 panels; labels never route individual spikes."""
import copy
import hashlib
import json
import re

SPANS=(25,50,100,200,480)
RECIPIENTS=(1,2,4,8,16)
POLICIES=('same_historical_target','cyclic_historical_targets')
CORPUS_BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/'
PANEL_BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/common-input-panels-v1/'


def need(condition,reason):
    if not condition:raise ValueError('p8_common_inputs_'+reason)


def raw_record(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def canonical(value):return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()


def corpus_path(span):
    need(type(span) is int and span in SPANS,'span')
    return CORPUS_BASE+f'span{span}_f20000.json'


def load_corpus(raw,span):
    need(type(raw) is bytes and 0<len(raw)<=1024**2,'corpus_bytes')
    value=json.loads(raw)
    need(value.get('kind')=='axone_main_input_corpus' and type(value.get('schema_version')) is int and value.get('schema_version')==1 and
        value.get('nominal_span_ms')==span and value.get('M')==4 and value.get('frequency_hz')==20000,'corpus_scope')
    seen=set();ids=set()
    for group,count in (('historical_matrix',8),('calibration_foils',16),('independent_test_foils',256)):
        rows=value.get(group);need(type(rows) is list and len(rows)==count,'complete_'+group)
        for row in rows:
            need(type(row) is dict and type(row.get('id')) is str and row['id'] not in ids,'unique_row_id')
            ids.add(row['id']);ticks=row.get('expected_source_ticks');isi=row.get('isi_s')
            need(type(ticks) is list and len(ticks)==4 and all(type(t) is int and 0<t<=30000 for t in ticks) and
                all(a<b for a,b in zip(ticks,ticks[1:])),'four_ordered_source_ticks')
            need(type(isi) is list and len(isi)==4 and all(type(x) in (int,float) and 0<x<1 for x in isi),'four_original_isi')
            key=tuple(ticks);need(key not in seen,'physical_input_overlap');seen.add(key)
    need(value['target']==value['historical_matrix'][0],'original_p4_target')
    need([row['id'] for row in value['historical_matrix']]==[f'matrix_{i}' for i in range(8)],'historical_order')
    return value


def identifier(span,count,policy,offset):
    need(type(count) is int and count in RECIPIENTS,'recipient_count')
    need(policy in POLICIES and type(offset) is int and 0<=offset<8,'target_policy')
    corpus_path(span)
    tag='same' if policy==POLICIES[0] else 'cyclic'
    return f'p8_inputs_span{span}_r{count:02d}_{tag}_offset{offset}'


def build(raw,span,count,policy,offset,*,corpus_bin_commit):
    need(type(corpus_bin_commit) is str and re.fullmatch('[0-9a-f]{40}',corpus_bin_commit),'input_git_commit')
    id=identifier(span,count,policy,offset);corpus=load_corpus(raw,span)
    indices=[offset if policy==POLICIES[0] else (offset+i)%8 for i in range(count)]
    unique=sorted(set(indices));position={target:i for i,target in enumerate(unique)};u=len(unique)
    receivers=[dict(id=f'R{i+1:02d}',target_historical_index=target,target_id=corpus['historical_matrix'][target]['id'],
        selected_target_pool_index=position[target],calibration_foil_pool_range=[u,u+16],test_foil_pool_range=[u,u+256],
        maximum_primary_calibration_windows=51,primary_test_windows=257,historical_windows=8,cold_target_windows=1,
        matches_original_p4_target=target==0) for i,target in enumerate(indices)]
    maximum_windows=3*(u+16)+(u+256)+8+u
    roster_fingerprint=hashlib.sha256(canonical(dict(corpus_record=raw_record(raw),ordered_target_indices=indices,
        frequency_hz=20000,M=4,end_tick=30000))).hexdigest()
    return dict(kind='axone_p8_common_input_panel',schema_version=1,id=id,runtime_execution_allowed=False,
        scientific_training_performed=False,frequency_hz=20000,M=4,end_tick=30000,span_ms=span,
        corpus=dict(bin_commit=corpus_bin_commit,workspace_path=corpus_path(span),record=raw_record(raw)),
        source=dict(dataset_class='NDatasetMatrix',generator_class='NPulseGeneratorTransit',amplitude=1,pulse_width_s=.001,
            frequency_deviation=0,state_generation=2,loop_samples=False,advance_sample_after_burst=False,
            use_transit_signal=False,use_pattern_output=False,source_delay_ticks_lower_bound=30002,
            one_generator_full_packet_to_every_physical_path=True,pulse_ordinal_routing=False,
            labels_for_external_observation_only=True),
        target_policy=policy,target_offset=offset,receiver_count=count,unique_target_classes=u,receivers=receivers,
        input_roster_fingerprint_sha256=roster_fingerprint,input_fingerprint_is_not_model_or_experiment_identity=True,
        phases=dict(private_training=dict(selected_receiver_target_only=True,cal_or_test_foils_available=False),
            shared_training_probe=dict(group='historical_matrix',indices=list(range(8)),independent_test=False),
            calibration=dict(target_historical_indices=unique,foil_group='calibration_foils',foil_count=16,
                maximum_passes=3,maximum_global_windows=3*(u+16),per_receiver_selection='own_target_plus_original_sixteen_foils'),
            independent_test=dict(target_historical_indices=unique,foil_group='independent_test_foils',foil_count=256,
                global_windows=u+256,model_and_threshold_freeze_required=True,
                per_receiver_selection='own_target_plus_original_256_foils'),
            historical_readout=dict(group='historical_matrix',indices=list(range(8)),global_windows=8,
                separate_from_test_phase=True,independent_if_used_in_shared_training=False),
            cold_target_replay=dict(target_historical_indices=unique,global_windows=u)),
        evaluation=dict(reset_all_physics_before_every_complete_window=True,test_used_for_selection=False,
            per_receiver_calibration_does_not_use_other_receivers_positive_windows=True,
            thresholds_change_only_between_closed_windows=True,maximum_complete_global_windows=maximum_windows,
            maximum_root_samples=maximum_windows*30001,maximum_receiver_sample_vectors=maximum_windows*30001*count,
            scalar_inventory_and_primary_byte_admission_still_required=True),
        interpretation=dict(panels_are_not_experiments=True,duplicate_targets_are_not_new_classes=True,
            training_calibration_test_and_historical_metrics_separate=True,
            shared_target_rosters_do_not_prove_feasibility_or_conflict=True,full_P8_accepted=False))


def validate(panel,raw,*,corpus_bin_commit):
    expected=build(raw,panel['span_ms'],panel['receiver_count'],panel['target_policy'],panel['target_offset'],corpus_bin_commit=corpus_bin_commit)
    need(panel==expected,'panel_or_corpus_binding_changed')
    return True


def rows_for_phase(panel,raw,phase,*,receiver_id=None):
    """Return exact original rows; this does not operate a model or select thresholds."""
    validate(panel,raw,corpus_bin_commit=panel['corpus']['bin_commit']);corpus=load_corpus(raw,panel['span_ms'])
    need(phase in panel['phases'],'phase')
    if phase=='private_training':
        selected=[r for r in panel['receivers'] if r['id']==receiver_id];need(len(selected)==1,'selected_receiver')
        return [copy.deepcopy(corpus['historical_matrix'][selected[0]['target_historical_index']])]
    need(receiver_id is None,'unselected_global_phase')
    if phase in ('shared_training_probe','historical_readout'):return copy.deepcopy(corpus['historical_matrix'])
    value=panel['phases'][phase];rows=[corpus['historical_matrix'][i] for i in value['target_historical_indices']]
    if 'foil_group' in value:rows+=corpus[value['foil_group']]
    return copy.deepcopy(rows)


def expected_label(panel,raw,receiver_id,row):
    validate(panel,raw,corpus_bin_commit=panel['corpus']['bin_commit']);corpus=load_corpus(raw,panel['span_ms'])
    selected=[r for r in panel['receivers'] if r['id']==receiver_id];need(len(selected)==1,'label_receiver')
    declared=[r for group in ('historical_matrix','calibration_foils','independent_test_foils') for r in corpus[group] if r['id']==row.get('id')]
    need(len(declared)==1 and row==declared[0],'undeclared_row_or_changed_source')
    return row['expected_source_ticks']==corpus['historical_matrix'][selected[0]['target_historical_index']]['expected_source_ticks']


def label_table(panel,raw):
    """External observation labels; the generator and local timing rule do not consume them."""
    validate(panel,raw,corpus_bin_commit=panel['corpus']['bin_commit']);corpus=load_corpus(raw,panel['span_ms'])
    rows=[row for group in ('historical_matrix','calibration_foils','independent_test_foils') for row in corpus[group]]
    return {receiver['id']:{row['id']:row['expected_source_ticks']==corpus['historical_matrix'][receiver['target_historical_index']]['expected_source_ticks']
        for row in rows} for receiver in panel['receivers']}


def configuration_set(loader,*,corpus_bin_commit):
    values={}
    for span in SPANS:
        raw=loader(corpus_path(span))
        for count in RECIPIENTS:
            for policy in POLICIES:
                for offset in range(8):
                    panel=build(raw,span,count,policy,offset,corpus_bin_commit=corpus_bin_commit)
                    values[PANEL_BASE+panel['id']+'.json']=canonical(panel)
    return values
