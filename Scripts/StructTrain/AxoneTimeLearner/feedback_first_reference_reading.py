"""Independent numeric reading of declared first-reference windows; no model runner."""
import copy
import csv
import hashlib
import io
import json
import math
import re
import struct

COLUMNS=('tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output')
GAINS=(0.,.005,.02,.05,.1,.2,.5)
MEMBRANES=('Dendrite1_1','Dendrite2_1','Soma1','Soma2')
MAX_BYTES=1024**2


def need(value,reason):
    if not value:raise ValueError('feedback_first_reference_'+reason)


def finite(value):
    need(type(value) in (int,float) and math.isfinite(value),'finite_number')
    return float(value)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def json_bytes(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'json_budget')
    def bad(value):raise ValueError('feedback_first_reference_nonfinite_json')
    def unique(pairs):
        value={}
        for key,item in pairs:
            need(key not in value,'duplicate_json_key');value[key]=item
        return value
    return json.loads(raw.decode('utf-8-sig'),parse_constant=bad,object_pairs_hook=unique)


def events(values):
    result=[];start=None;peak=None
    for tick,value in enumerate(values):
        if value>.5:
            if start is None:start=tick;peak=value
            else:peak=max(peak,value)
        elif start is not None:
            result.append(dict(onset_tick=start,end_tick=tick,peak=peak,right_censored=False));start=None
    if start is not None:result.append(dict(onset_tick=start,end_tick=None,peak=peak,right_censored=True))
    return result


def trace(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'csv_budget')
    reader=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    need(next(reader,None)==list(COLUMNS),'csv_header')
    rows=[]
    for cells in reader:
        need(len(rows)<601 and len(cells)==9,'csv_shape')
        values=[finite(float(v)) for v in cells]
        tick=len(rows);need(values[0]==tick and abs(values[1]-tick/2000.)<=1e-12,'csv_tick_time')
        rows.append(values)
    need(len(rows)==601,'csv_full_window')
    pulse={name:events([r[c] for r in rows]) for name,c in (('source',2),('first_terminal',3),('last_terminal',4),('receiver_output',8))}
    need([v['onset_tick'] for v in pulse['source']]==[20,180],'source_packet')
    for name in ('first_terminal','last_terminal'):
        need([v['onset_tick'] for v in pulse[name]]==[32,192],'unchanged_axonal_packet')
    need(all(not e['right_censored'] for n in ('source','first_terminal','last_terminal') for e in pulse[n]),'censored_input')
    potentials=[]
    for name,column in (('soma_first',5),('soma_last',6),('lt_input',7)):
        values=[r[column] for r in rows]
        peaks=[i for i in range(1,600) if values[i]>values[i-1] and values[i]>=values[i+1]]
        potentials.append(dict(name=name,minimum=min(values),maximum=max(values),final=values[-1],
            numerical_local_maximum_count=len(peaks),
            largest_local_maxima=[dict(tick=i,time_s=i/2000.,value=values[i]) for i in sorted(sorted(peaks,key=lambda i:(-values[i],i))[:8])]))
    summary=dict(samples=601,columns=9,events=pulse,potentials=potentials,
        source_and_terminal_signature=digest([r[2:5] for r in rows]),
        potential_units='arbitrary_model_units',numerical_extrema_are_not_native_wave_assignments=True)
    return rows,summary


def parameter(node,name):
    value=node['parameters'][name]
    need(value['binding'] is False,'bound_physical_parameter')
    data=value['data'];need(data['type']=='binary64' and type(data['value']) is str and re.fullmatch('[0-9a-f]{16}',data['value']),'canonical_binary64')
    return finite(struct.unpack('>d',bytes.fromhex(data['value']))[0])


def receiver(identity,gain):
    need(identity.get('kind')=='semantic_model_identity' and identity.get('schema_version')==2 and identity.get('valid') is True,'receiver_identity')
    need(identity.get('canonical_encoding')=='length-framed-utf8-binary64-v1','canonical_encoding')
    model=copy.deepcopy(identity['model']);need(model['schema_version']==2,'model_schema')
    nodes=model['nodes'];need(type(nodes) is list and 5<=len(nodes)<=128,'receiver_nodes')
    paths=[n['path'] for n in nodes];need(len(paths)==len(set(paths)),'duplicate_receiver_path')
    by_path={n['path']:n for n in nodes}
    actual={}
    for name in MEMBRANES:
        node=by_path['$.'+name];need(node['frequency_hz']=='2000','physical_frequency')
        actual[name]=parameter(node,'FeedbackGain');need(actual[name]==finite(gain),'physical_gain')
        node['parameters']['FeedbackGain']['data']['value']='CONTROLLED_GAIN'
    need({n['path'] for n in nodes if 'FeedbackGain' in n['parameters']}=={'$.'+n for n in MEMBRANES},'exact_four_gains')
    need(parameter(by_path['$.LTZone'],'Threshold')==.0035,'physical_threshold')
    for name in MEMBRANES:
        for channel in ('ExcChannel','InhChannel'):
            need(parameter(by_path['$.'+name+'.'+channel],'Capacity')==1e-9,'physical_capacity')
    for name in ('Dendrite1_1','Dendrite2_1'):
        need(parameter(by_path['$.'+name+'.ExcSynapse1'],'Resistance')==86e6,'physical_resistance')
        data=by_path['$.'+name]['parameters']['NumExcitatorySynapses']['data']
        need(data['type']=='signed_integer' and data['value']=='1','initial_receiving_bank')
    root=by_path['$']['class'];need(root.startswith('AxoneManaged_') and root.endswith('_Neuron'),'profile_namespace')
    prefix=root[:-len('Neuron')]
    def normalize(v):
        if isinstance(v,dict):return {k:normalize(item) for k,item in v.items()}
        if isinstance(v,list):return [normalize(item) for item in v]
        if isinstance(v,str) and v.startswith(prefix):return 'AxoneManaged_PROFILE_'+v[len(prefix):]
        return v
    return dict(actual_gains=actual,threshold=.0035,fixed_receiver_signature=digest(normalize(model)),
        comparison_exclusions=['four FeedbackGain values','declared class-image namespace prefix'])


def read_probe(probe,raw_csv,*,gain):
    rows,summary=trace(raw_csv)
    need(probe['capture_complete'] is True and probe['packet_preserved'] is True,'complete_packet_capture')
    ev=probe['evidence'];need(ev['kind']=='timelearner_native_probe_evidence' and ev['evidence_schema_version']==2,'evidence_schema')
    need(ev['prepared']['routing']=='axone_full_burst' and ev['prepared']['input_id']=='axon_first','first_reference_routing')
    o=ev['observation'];need(o['complete'] is True and type(o['valid']) is bool and type(o['sample_count']) is int and o['sample_count']==601,'native_complete')
    spec=o['specification'];need(spec['schema_version']==3 and spec['wave_assignment']=='ordered_whole_burst' and spec['peak_selection']=='assigned_burst_wave','native_policy')
    need(spec['begin']==0 and abs(finite(spec['end'])-.3)<=1e-12 and spec['maximum_samples']==601 and spec['maximum_sample_gap']==.0005,'native_window')
    need(spec['expected_stimulus_ids']==['pulse0','pulse1'],'native_stimuli')
    profile=spec['stimulus_profile'];need(profile==dict(generator_class='NPulseGeneratorTransit',amplitude=1,pulse_length=.001,
        frequency_hz=2000,frequency_deviation=0,use_transit_signal=False,use_pattern_output=False),'ordinary_generator')
    need(type(o['reasons']) is list and all(type(v) is str for v in o['reasons']),'native_reasons')
    peaks=o['peaks'];assignments=o['burst_assignments']
    need(type(peaks) is list and len(peaks)==2 and {p['input_id'] for p in peaks}=={'axon_first','axon_last'},'native_peaks')
    need(type(assignments) is list and len(assignments)==2 and {a['channel'] for a in assignments}=={0,1},'native_assignments')
    for a in assignments:
        for wave in a['waves']:
            time=finite(wave['time']);tick=round(time*2000)
            need(0<=tick<=600 and abs(time-tick/2000.)<=1e-12,'native_wave_tick')
            need(abs(finite(wave['raw_potential'])-rows[tick][5+a['channel']])<=1e-12,'native_wave_trace')
    if o['valid']:
        need(not o['reasons'] and all(p['validity']=='valid' for p in peaks),'valid_native_peaks')
        for a in assignments:
            need(a['validity']=='valid' and [w['stimulus_id'] for w in a['waves']]==['pulse0','pulse1'],'valid_whole_burst')
        for p in peaks:
            channel=0 if p['input_id']=='axon_first' else 1
            matching=[w for a in assignments if a['channel']==channel for w in a['waves'] if w['stimulus_id']==p['stimulus_id']]
            need(len(matching)==1 and p['time']==matching[0]['time'] and p['raw_potential']==matching[0]['raw_potential'],'assigned_selected_peak')
    else:need(bool(o['reasons']),'invalid_without_reason')
    summary.update(receiver=receiver(probe['receiver_model_identity'],gain),native_observation_valid=o['valid'],
        native_reasons=copy.deepcopy(o['reasons']),native_peaks=copy.deepcopy(peaks),native_burst_assignments=copy.deepcopy(assignments),
        execution_attested=False,training_attested=False,classification_evaluated=False)
    return summary


def read_case(gain,feasibility,probe,raw_csv):
    need(feasibility['kind']=='axone_feedback_first_reference_feasibility' and feasibility['schema_version']==1,'feasibility_schema')
    need(feasibility['potential_units']=='arbitrary_model_units' and finite(feasibility['feedback_gain'])==gain and feasibility['receiver_threshold']==.0035,'feasibility_units_gain')
    need(feasibility['frequency_hz']==2000 and feasibility['end_tick']==600 and feasibility['source_M']==2 and feasibility['source_isi_s']==[.01,.08],'feasibility_input')
    need(all(feasibility[k] is True for k in ('only_first_reference_requested','capture_complete','packet_preserved')),'first_reference_only')
    need(all(feasibility[k] is False for k in ('ordered_whole_burst_criterion_changed','full_training_executed',
        'classification_evaluated','full_P8_accepted','actual_bank_write_required_in_this_probe')),'no_scientific_promotion')
    report=feasibility['managed_report']
    need(report['kind']=='axone_managed_training_attempt' and all(type(report[k]) is int and report[k]==1 for k in ('requested_presentations','actual_presentations')),'one_actual_window')
    need(report['training_complete'] is False and report['classification_evaluated'] is False and 'final_certificate' not in report,'no_training_certificate')
    need(all(row.get('kind')=='presentation' and row.get('purpose')=='CapturingReferences' and row.get('input_index')==0 for row in report['journal']),'no_search_or_mutation')
    result=read_probe(probe,raw_csv,gain=gain)
    need(type(feasibility['wave_assignment_valid']) is bool and feasibility['wave_assignment_valid']==result['native_observation_valid'],'consistent_native_verdict')
    readbacks=feasibility['actual_membrane_readbacks']
    need(len(readbacks)==4 and {r['path'] for r in readbacks}==set(MEMBRANES) and
        all(finite(r['feedback_gain'])==result['receiver']['actual_gains'][r['path']] for r in readbacks),'readback_identity_agreement')
    return result


def read_grid(test_ids,cases):
    need(len(test_ids)==len(set(test_ids))==7 and type(cases) is list and len(cases)==7,'whole_grid_required')
    need([case['test_id'] for case in cases]==list(test_ids) and [case['gain'] for case in cases]==list(GAINS),'exact_grid')
    results=[dict(test_id=c['test_id'],gain=c['gain'],reading=read_case(c['gain'],c['feasibility'],c['probe'],c['csv'])) for c in cases]
    need(len({r['reading']['source_and_terminal_signature'] for r in results})==1,'fixed_packet_waveforms')
    need(len({r['reading']['receiver']['fixed_receiver_signature'] for r in results})==1,'other_receiver_physics_changed')
    return dict(kind='axone_feedback_first_reference_numeric_reading',schema_version=1,conditions=7,samples_read=4207,
        cases=results,execution_attested=False,training_attested=False,classification_evaluated=False,full_P8_accepted=False,
        profile_selected_automatically=False,potential_units='arbitrary_model_units')
