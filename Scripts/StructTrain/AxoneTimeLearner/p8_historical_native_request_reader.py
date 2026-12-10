"""Read decoded C++ request rows against the actual historical source files.

This verifies the engineering request bridge only, never a physical freeze,
Cal/Test outcome or scientific P8. The caller must independently verify the
closed Native Job, runtime, exact staged packet and retained output archive.
No C++ output is produced or inferred by this reader.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

import p8_common_input_panels as panels
import p8_independent_evaluation as evaluation

MIB=1024**2
SPANS=(25,50,100,200,480)
RECIPIENTS=(1,2,4,8,16)
PHASES=('IndependentTest','HistoricalReadout','ColdTargetReplay')
FREEZE_FIELDS=('export_manifest_sha256','calibration_report_sha256','tree_sha256',
               'source_model_sha256','bindings_sha256')


def need(value,reason):
    if not value:raise ValueError('P8_historical_native_read_'+reason)


def strict(raw):
    need(type(raw) is bytes and 0<len(raw)<=MIB, 'json_line_budget')
    def pairs(rows):
        value={}
        for key,item in rows:
            need(key not in value, 'duplicate_json_key');value[key]=item
        return value
    def constant(_):raise ValueError('P8_historical_native_read_nonfinite_json')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=constant)
    need(type(value) is dict, 'json_object');return value


def same(actual,expected,path='root'):
    """JSON numeric storage may vary; booleans never become integers."""
    if type(expected) is dict:
        need(type(actual) is dict and set(actual)==set(expected), 'fields_'+path)
        for key,value in expected.items():same(actual[key],value,path+'.'+key)
    elif type(expected) is list:
        need(type(actual) is list and len(actual)==len(expected), 'list_'+path)
        for i,value in enumerate(expected):same(actual[i],value,path+'.'+str(i))
    elif type(expected) in (int,float):
        need(type(actual) in (int,float) and math.isfinite(actual) and actual==expected, 'number_'+path)
    else:need(type(actual) is type(expected) and actual==expected, 'value_'+path)


def bits(number):
    need(type(number) in (int,float) and math.isfinite(number), 'finite_binary64')
    return struct.pack('>d',number).hex()


def record(path,maximum):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)) and
        0<before.st_size<=maximum, 'bounded_regular_file')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(MIB),b''):digest.update(raw)
    after=path.stat()
    need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),
         'file_changed_during_read')
    return dict(bytes=before.st_size,sha256=digest.hexdigest())


def source_trial(row,*,corpus=False,end_tick=None):
    return dict(sample_id=row['id'] if corpus else row['sample_id'],isi_s=list(row['isi_s']),
        source_ticks=list(row['expected_source_ticks'] if corpus else row['source_ticks']),
        end_tick=end_tick if corpus else row['end_tick'])


def decoded_trials(rows):
    return [dict(sample_id=r['sample_id'],isi_bits=[bits(x) for x in r['isi_s']],
        source_ticks=list(r['source_ticks']),end_tick=r['end_tick']) for r in rows]


def expected_from_sources(panel_id,phase,cold_index,bundle,span):
    """No call to mapper.build or to an expected-output generator from C++."""
    need(type(bundle) is dict and set(bundle)=={'evaluation','panel','corpus'} and
        all(type(raw) is bytes and 0<len(raw)<=MIB for raw in bundle.values()), 'three_exact_sources')
    source,panel,corpus=(strict(bundle[k]) for k in ('evaluation','panel','corpus'))
    evaluation.validate(source,bundle['panel'],bundle['corpus'])
    panels.load_corpus(bundle['corpus'],span)
    need(panel['id']==panel_id and source['id']==panel_id.replace('p8_inputs_','p8_eval_') and
        source['frequency_hz']==20000 and panel['span_ms']==span, 'actual_panel_identity')
    need(phase in PHASES, 'phase')
    unique=source['unique_target_classes']
    selected,=[r for r in source['phases'] if r['purpose']==phase]
    if phase=='ColdTargetReplay':
        need(type(cold_index) is int and 0<=cold_index<unique and len(selected['trials'])==unique, 'cold_ordinal')
        trials=[source_trial(selected['trials'][cold_index])];ordinal=cold_index
    else:
        need(cold_index is None, 'noncold_index');trials=[source_trial(r) for r in selected['trials']];ordinal=0
    test,=[r for r in source['phases'] if r['purpose']=='IndependentTest']
    targets=[source_trial(r) for r in test['trials'][:unique]]
    cal=[source_trial(r,corpus=True,end_tick=source['end_tick']) for r in corpus['calibration_foils']]
    foil_ids=[r['sample_id'] for r in test['trials'][unique:]] if phase=='IndependentTest' else []
    need(len(cal)==16 and (phase!='IndependentTest' or len(foil_ids)==256), 'complete_cal_test_separation')
    digest=lambda role:hashlib.sha256(('metadata_only479/'+panel_id+'/'+role).encode()).hexdigest()
    frozen={key:digest(key) for key in FREEZE_FIELDS}
    recipients=[dict(receiver_id=r['receiver_id'],target_sample_id=r['target_sample_id'],
        model_sha256=digest(r['receiver_id']),threshold=1.,calibration_state='NoMeasuredGap') for r in source['recipients']]
    request=dict(kind='axone_arbor_independent_evaluation_request',schema_version=1,
        run_id='metadata_only479/'+panel_id,frequency_hz=20000,phase=phase,first_ordinal=ordinal,
        targets=targets,trials=trials,calibration_foils=cal,test_foil_sample_ids=foil_ids,
        recipients=recipients,freeze=frozen,limits=dict(maximum_window_scalars=16000000,maximum_window_events=200000))
    projections=[]
    for recipient in recipients:
        if phase=='HistoricalReadout':indices=list(range(8))
        elif phase=='ColdTargetReplay':indices=[0] if trials[0]['sample_id']==recipient['target_sample_id'] else []
        else:indices=[i for i,row in enumerate(trials) if row['sample_id']==recipient['target_sample_id'] or row['sample_id'] in foil_ids]
        projections.append(indices)
    decoded=dict(run_id=request['run_id'],frequency_hz=20000,phase=phase,first_ordinal=ordinal,
        targets=decoded_trials(targets),trials=decoded_trials(trials),calibration_foils=decoded_trials(cal),
        test_foil_sample_ids=foil_ids,freeze=frozen,limits=request['limits'],primary_projections=projections,
        recipients=[dict(receiver_id=r['receiver_id'],target_sample_id=r['target_sample_id'],
            model_sha256=r['model_sha256'],threshold_bits=bits(r['threshold']),calibration_state=r['calibration_state']) for r in recipients])
    refs={key:dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for key,raw in bundle.items()}
    return request,decoded,refs,unique


def packet_header(span):
    return dict(kind='axone_P8_historical_native_request_matrix',schema_version=1,span_ms=span,frequency_hz=20000,M=4,
        expected_panels=80,expected_requests=384,actual_model_freeze_attested=False,scientific_P8_admitted=False,models_allowed=False)


def panel_universe(span):
    return {f'p8_inputs_span{span}_r{n:02d}_{policy}_offset{o}' for n in RECIPIENTS
            for policy in ('same','cyclic') for o in range(8)}


def verify_span(packet_path,decoded_path,source_loader):
    """Stream one admitted span. Caller supplies its Git-bound source loader."""
    need(callable(source_loader), 'source_loader_required')
    packet_record=record(packet_path,32*MIB);decoded_record=record(decoded_path,64*MIB)
    seen={};refs={};sources={}
    with Path(packet_path).open('rb') as packet,Path(decoded_path).open('rb') as native:
        def line(stream):
            raw=stream.readline(MIB+1);need(raw.endswith(b'\n') and len(raw)<=MIB, 'complete_bounded_line');return strict(raw)
        header=line(packet);span=header.get('span_ms')
        need(type(span) is int and span in SPANS, 'known_span');same(header,packet_header(span));same(line(native),header)
        universe=panel_universe(span)
        for row_number in range(384):
            row,actual=line(packet),line(native)
            need(set(row)=={'kind','panel_id','source_evaluation_record','phase','cold_index','request'} and
                row['kind']=='axone_P8_historical_native_request_row' and row['panel_id'] in universe, 'packet_row_schema')
            panel_id=row['panel_id'];phase=row['phase'];cold=row['cold_index']
            need(type(phase) is str and phase in PHASES, 'known_phase')
            if panel_id not in sources:sources[panel_id]=source_loader(panel_id)
            expected,decoded,source_refs,unique=expected_from_sources(panel_id,phase,cold,sources[panel_id],span)
            same(row['source_evaluation_record'],source_refs['evaluation'],'evaluation_record')
            same(row['request'],expected,'declared_request')
            # Compare input ISI at binary64 precision as well as by JSON number.
            for key in ('targets','trials','calibration_foils'):
                same(decoded_trials(row['request'][key]),decoded[key],'request_binary64_'+key)
            same(actual,dict(kind='axone_P8_historical_native_decoded_row',panel_id=panel_id,
                source_evaluation_record=source_refs['evaluation'],cold_index=cold,decoded=decoded),'native_row')
            key=(phase,expected['first_ordinal']);seen.setdefault(panel_id,set())
            need(key not in seen[panel_id], 'duplicate_phase_ordinal');seen[panel_id].add(key)
            current=dict(records=source_refs,unique_target_classes=unique)
            need(panel_id not in refs or refs[panel_id]==current, 'source_changed_between_requests');refs[panel_id]=current
        need(packet.read(1)==b'', 'extra_input_rows')
        same(line(native),dict(kind='axone_P8_historical_native_decoded_completion',span_ms=span,panels=80,
            requests=384,callbacks_invoked=0,models_executed=False,actual_model_freeze_attested=False,scientific_P8_admitted=False),
            'native_completion')
        need(native.read(1)==b'', 'extra_native_rows')
    need(set(seen)==universe and len(refs)==80, 'all80_real_panels')
    for panel_id,keys in seen.items():
        unique=refs[panel_id]['unique_target_classes']
        need(keys=={('IndependentTest',0),('HistoricalReadout',0),
            *(('ColdTargetReplay',i) for i in range(unique))}, 'complete_each_panel_phases')
    need(record(packet_path,32*MIB)==packet_record and record(decoded_path,64*MIB)==decoded_record, 'retained_inputs_changed')
    canonical=json.dumps(refs,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return dict(kind='axone_P8_historical_native_request_span_reading',schema_version=1,span_ms=span,panels=80,phase_requests=384,
        input_packet=dict(path=str(Path(packet_path)),**packet_record),decoded_output=dict(path=str(Path(decoded_path)),**decoded_record),
        source_records_sha256=hashlib.sha256(canonical).hexdigest(),all_binary64_values_verified=True,
        all_source_ticks_verified=True,complete_receiver_rosters_verified=True,primary_projections_verified=True,
        actual_model_freeze_attested=False,scientific_P8_admitted=False,models_executed_by_reader=False,
        native_process_closure_verified_by_this_module=False)


def complete_matrix(rows):
    need(type(rows) is list and len(rows)==5 and all(type(r) is dict for r in rows), 'five_actual_span_readings')
    need([r['span_ms'] for r in rows]==list(SPANS), 'ordered_all_spans')
    for row in rows:
        need(row['kind']=='axone_P8_historical_native_request_span_reading' and row['schema_version']==1 and
            row['panels']==80 and row['phase_requests']==384 and all(row[k] is True for k in
            ('all_binary64_values_verified','all_source_ticks_verified','complete_receiver_rosters_verified','primary_projections_verified')) and
            row['actual_model_freeze_attested'] is row['scientific_P8_admitted'] is row['models_executed_by_reader'] is False,
            'accepted_each_span_metadata')
    return dict(kind='axone_P8_historical_native_request_matrix_reading',schema_version=1,panels=400,phase_requests=1920,
        spans_ms=list(SPANS),span_readings=rows,engineering_mapping_readback_complete=True,
        scientific_P8_admitted=False,actual_model_freeze_attested=False,models_executed_by_reader=False)
