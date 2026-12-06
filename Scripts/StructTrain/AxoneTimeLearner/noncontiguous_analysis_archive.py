"""One strict partial-analysis role; no frozen adapter or Native role is changed."""
import hashlib,importlib.util,json,math,sys
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b\Scripts\StructTrain\AxoneTimeLearner\Seal-Server15Attempt.py')
BASE_SHA='4a035a2bb11a6c6be6d5aa0ebf1dcc0fea4a76105a0c0ffe0233f67ba0b4b973'
KIND='axone_retained_noncontiguous_main_evaluation_analysis'
CASE='axone_span200_c1000pf_ns_hetero_s07_b2048'
BAD={'test182':(524288,'3d43d334c5552d9e295f69c11f03a1fcdf847905d693b1a3f0cccec96ca747c8'),
     'test190':(4194304,'4bcb88454f9617001e762732cc209274ac016521be26e013285644d8e75d3a3d')}

def need(value,why):
    if not value:raise ValueError('noncontiguous_archive_'+why)

def validate(document):
    need(document.get('kind')==KIND and type(document.get('schema_version'))is int and document['schema_version']==2,'format')
    need(document.get('finished')is True and type(document.get('analysis_complete'))is bool and
        document.get('original_failure_preserved')is True,'terminal')
    for key in ('model_executed','new_training','new_calibration','native_execution_verified','complete_test_attested',
                'classification_attested','new_native_execution_authorized','missing_samples_reconstructed'):
        need(document.get(key)is False,'promotion_'+key)
    need(document.get('case_id')==CASE and document.get('original_runtime_root')=='b80d969ba8fdd93227673bb6a48047aa28b70c42',
        'original_case')
    if document['analysis_complete']:
        need(document.get('numeric_identity_audit_complete')is True and document.get('original_runtime_provenance_status_unchanged')is True and
            document.get('original_window_order_preserved')is True and document.get('ledger_reconstruction_declared')is True,'numeric_scope')
        checked=document['checked_windows'];ledger=document['derived_window_ledger'];count=document['actual_windows']
        need(type(count)is int and count==212 and count==len(checked)==document['progress_windows']==document['candidate_windows'],'counts')
        need(type(document['actual_samples'])is int and document['actual_samples']==count*30001,'samples')
        need(document['original_indexed_windows']==document['original_complete_sample_windows']==214 and
            document['original_actual_source_presentations']==215,'original_counters')
        planned=([(f'cal{i}','Characterization')for i in range(17)]+[(f'test{i}','independent_Test')for i in range(257)]+
            [(f'historical{i}','historical_matrix')for i in range(8)]+[('target-replay','cold_target_replay')])
        retained=planned[:214];accepted=[row for row in retained if row[0]not in BAD]
        need([(row['id'],row['phase'])for row in checked]==accepted,'all_complete_retained_windows')
        need([row['id']for row in ledger]==[row[0]for row in retained],'complete_original_packet_ledger')
        need([(row['id'],row['phase'])for row in document['missing_windows']]==[row for row in planned if row not in accepted],
            'all_missing_windows')
        rejected=document['rejected_windows'];need(type(rejected)is list and [row['id']for row in rejected]==list(BAD),'exact_declared_rejections')
        for row in rejected:
            size,digest=BAD[row['id']]
            need(row['raw_bytes']==size and row['raw_sha256']==digest and row['model_window_repeated']is False and
                row['native_observation_substituted_for_CSV']is False,'identified_rejection')
            packet=next(packet for packet in ledger if packet['id']==row['id'])
            need(packet['trace']['raw_sha256']==digest and packet['trace']['raw_bytes']==size,'rejected_packet_record')
        gaps=document['clock_gaps'];need(type(gaps)is list and len(gaps)==2,'two_explicit_clock_gaps')
        by_id={row['id']:row for row in checked}
        for gap,pair in zip(gaps,(('test181','test183'),('test189','test191'))):
            need((gap['before'],gap['after'])==pair and type(gap['skipped_original_windows'])is int and
                gap['skipped_original_windows']==1 and gap['missing_samples_reconstructed']is False,'original_clock_gap')
            expected=gap['previous_end']+30002/20000
            need(math.isfinite(expected)and math.isfinite(gap['next_begin'])and
                abs(expected-gap['next_begin'])<=32*sys.float_info.epsilon*max(1.,abs(expected),abs(gap['next_begin'])),'gap_clock_lattice')
            need(gap['previous_end']==by_id[pair[0]]['end']and gap['next_begin']==by_id[pair[1]]['begin'],'gap_observations')
        cal=document['calibration'];need(type(cal['confirmed'])is bool and type(cal['threshold'])in (int,float)and math.isfinite(cal['threshold'])and cal['threshold']>0,'calibration')
        original=document['original_process'];need(original['all_processes_closed']is True and original['execution']=='process_error'and original['returncode']==1,'closed_original_failure')
    else:need(type(document.get('error'))is str and bool(document['error']),'explicit_analysis_failure')
    return dict(role='analysis',analysis_complete=document['analysis_complete'],
        process_closure='not_captured_for_auxiliary_analysis_process',scientific_verdict=None)

need(hashlib.sha256(BASE.read_bytes()).hexdigest()==BASE_SHA,'base_adapter_changed')
spec=importlib.util.spec_from_file_location('noncontiguous273_private_base',BASE)
_base=importlib.util.module_from_spec(spec);spec.loader.exec_module(_base);_original_terminal=_base.terminal

def terminal(attempt,role):
    if role=='analysis':
        document=json.loads((Path(attempt)/'result.json').read_bytes())
        if document.get('kind')==KIND:return validate(document)
    return _original_terminal(attempt,role)

_base.terminal=terminal
root_identity=_base.root_identity
seal=_base.seal
verify=_base.verify
