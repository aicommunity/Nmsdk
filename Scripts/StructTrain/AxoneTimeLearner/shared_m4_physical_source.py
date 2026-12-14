"""Reproducible M4 engineering coverage; generation does not execute a model."""
import copy,hashlib,json,math
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
OUTPUT=BASE+'P8/shared-m4-physical-v1/'
PREFIX='SharedM4/AxoneArborSharedM4Check.CapturesEveryM4TrialWithActualNsOrRsAndFreshLiveReadout/'
SPANS=(25,50,100,200,480);COUNTS=(2,4,8,16)
def need(value,why):
    if not value:raise ValueError('shared_m4_source_'+why)
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def record(name,raw):
    raw=raw.replace(b'\r\n',b'\n');return dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
def corpus_path(span):need(type(span)is int and span in SPANS,'span');return BASE+f'P6/main-inputs-v1/span{span}_f20000.json'
def corpus(raw,span):
    value=json.loads(raw);need(value.get('kind')=='axone_main_input_corpus'and type(value.get('schema_version'))is int and value['schema_version']==1 and
        value.get('M')==4 and value.get('frequency_hz')==20000 and value.get('nominal_span_ms')==span,'original_corpus')
    rows=value.get('historical_matrix');need(type(rows)is list and len(rows)==8 and value.get('target')==rows[0],'eight_original_rows')
    need([r['id']for r in rows]==['matrix_'+str(i)for i in range(8)],'historical_order')
    for row in rows:
        isi=row.get('isi_s');ticks=row.get('expected_source_ticks');decimals=row.get('historical_isi_decimal_s')
        need(type(isi)is list and len(isi)==4 and all(type(v)in(int,float)and math.isfinite(v)and v>0 for v in isi),'whole_positive_packet')
        need(type(ticks)is list and len(ticks)==4 and all(type(t)is int and 0<t<30000 for t in ticks)and ticks==sorted(set(ticks)),'declared_ticks')
        need(type(decimals)is list and len(decimals)==4 and all(type(s)is str and float(s)==v for s,v in zip(decimals,isi)),'historical_decimal_identity')
    need(len({tuple(r['isi_s'])for r in rows})==8,'distinct_historical_packets');return value
def ids():return [f'span{s}_{n}_r{r}_{mode}'for s in SPANS for n in('ns','rs')for r in COUNTS for mode in('relative','uniform')]
def condition(raw,span,normalization,recipients,mode):
    need(normalization in('ns','rs')and type(recipients)is int and recipients in COUNTS and mode in('relative','uniform'),'factors')
    value=corpus(raw,span)
    banks=[dict(synapses=n,resistance_ohm=86e6)for n in(2,3,4,1)]if normalization=='ns'else[
        dict(synapses=1,resistance_ohm=r)for r in(43e6,60e6,120e6,86e6)]
    return dict(kind='axone_shared_m4_engineering_condition',schema_version=1,id=f'span{span}_{normalization}_r{recipients}_{mode}',
        M=4,frequency_hz=20000,span_ms=span,recipients=recipients,normalization='synapse_count'if normalization=='ns'else'tip_resistance',
        source_corpus_record=record(corpus_path(span),raw),
        trials=[dict(id=r['id'],split='calibration',isi_s=copy.deepcopy(r['isi_s']),source_ticks=copy.deepcopy(r['expected_source_ticks']))for r in value['historical_matrix']],
        receiver_target_policy='cycle_historical_matrix',receiving_banks=banks,search_mode=mode,end_tick=30000,
        source=dict(class_name='NPulseGeneratorTransit',dataset_class='NDatasetMatrix',amplitude=1.,pulse_width_s=.001,repeat_delay_s=2.,whole_packet_on_every_branch=True),
        receiver=dict(profile='NSPNeuronGen_derived_asymRm_D001_C1e9',initial_threshold=1.,channel_capacity_f=1e-9,feedback_gain=2.,receiving_cable_lengths=[1,1,1,1]),
        axon=dict(stem_carrier='NAxoneChain',stem_nodes=1,leaf_carrier='NAxoneChainAndDelay',leaf_nodes=3,node_capacity_f=25e-12,
            node_threshold=.02,node_lt_time_constant_s=.00144,initial_internode_delay_s=.002,editable_paths=['Leaf1.Delay1','Leaf2.Delay1'],
            minimum_delay_ticks=1,maximum_delay_ticks=12000,step_ticks=[1]),
        search=dict(maximum_candidates=2,maximum_commits=1,maximum_reserved_samples=960032,samples_per_calibration_pair=480016,
            response_anchor='last_stimulus',response_begin_offset_s=0.,response_end_offset_s=.1,reject_target_outside_window=True),
        samples_per_window=30001,maximum_calibration_windows=32,fresh_live_windows=8,maximum_total_native_samples=1200040,
        maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3,
        raw_format='TSV_full_joint_samples_with_per_receiver_native_source_and_spike_histories',
        independent_training_replicates=False,receiving_normalizers_frozen_during_shared_search=True,axonal_synapses_trained=False,
        private_training_performed=False,independent_Cal_Test_performed=False,classification_attested=False,full_P8_accepted=False,
        engineering_configuration_is_not_runtime_or_resource_admission=True)
def files(load):
    out={};conditions=[]
    for span in SPANS:
        raw=load(corpus_path(span))
        for norm in('ns','rs'):
            for count in COUNTS:
                for mode in('relative','uniform'):
                    c=condition(raw,span,norm,count,mode);name=OUTPUT+c['id']+'.json';out[name]=encoded(c);conditions.append(record(name,out[name]))
    index=dict(kind='axone_shared_m4_engineering_index',schema_version=1,conditions=conditions,condition_count=80,
        expected_test_ids=[PREFIX+i for i in ids()],models_executed=False,full_P8_accepted=False,independent_Cal_Test_performed=False)
    out[OUTPUT+'index.json']=encoded(index);return out
