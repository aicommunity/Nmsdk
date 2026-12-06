"""Register the actual retained numeric-result format, preserving its false Native/Test claims."""
import hashlib,importlib.util,json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path(r'C:\Projects\nmsdk-axone-control\partial-p6-source225\Seal-Server15Attempt.py')
BASE_SHA='174ec7685d8d41d0bf26f3ebbcad37c0caca249bd9301e0071ff8a18ac6361b5'
KIND='axone_retained_partial_window_numeric_identity_audit'
def need(value,why):
    if not value:raise ValueError('partial_numeric_archive_'+why)
def validate(document):
    need(document.get('kind')==KIND and document.get('schema_version')==1,'format')
    need(document.get('analysis_complete')is True and document.get('finished')is True and
        document.get('numeric_identity_audit_complete')is True and document.get('original_failure_preserved')is True,'complete_numeric_reading')
    need(all(document.get(name)is False for name in('model_executed','new_training','new_calibration','native_execution_verified',
        'complete_test_attested','classification_attested','new_native_execution_authorized')),'false_native_or_test_promotion')
    need(document.get('original_runtime_provenance_status_unchanged')is True and document.get('ledger_reconstruction_declared')is True,'original_evidence')
    need(document.get('original_runtime_root')=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and
        re.fullmatch(r'axone_span(25|50|100|200|480)_[a-z0-9_]+',document.get('case_id','')),'source_scope')
    checked=document['checked_windows'];ledger=document['derived_window_ledger'];count=document['actual_windows']
    need(type(count)is int and count==len(checked)==len(ledger)==document['progress_windows']==document['candidate_windows'],'counts')
    need(document['actual_samples']==count*30001 and all(type(document.get(k))is int for k in
        ('actual_samples','original_indexed_windows','original_complete_sample_windows','original_actual_source_presentations')),'sample_counts')
    need(document['original_indexed_windows']<=count<=document['original_complete_sample_windows']<=document['original_actual_source_presentations'],'original_counters')
    cal=[row for row in checked if row['phase']in('Characterization','Candidate','Confirmation')]
    need(len(cal)in(17,34,51)and checked[:len(cal)]==cal,'complete_Cal')
    planned=[(f'cal{i}',('Characterization','Candidate','Confirmation')[i//17])for i in range(len(cal))]
    planned += [(f'test{i}','independent_Test')for i in range(257)]
    planned += [(f'historical{i}','historical_matrix')for i in range(8)]+[('target-replay','cold_target_replay')]
    need(len(cal)<count<len(planned)and [(row['id'],row['phase'])for row in checked]==planned[:count],'proper_original_prefix')
    need([row['id']for row in ledger]==[row['id']for row in checked],'ledger_order')
    need([(row['id'],row['phase'])for row in document['missing_windows']]==planned[count:],'explicit_missing_windows')
    need(type(document['calibration']['confirmed'])is bool and math.isfinite(document['calibration']['threshold']),'calibration')
    process=document['original_process'];need(process['all_processes_closed']is True and process['execution']=='process_error'and process['returncode']==1,'closed_original_failure')
    return dict(role='analysis',analysis_complete=True,process_closure='not_captured_for_auxiliary_analysis_process',scientific_verdict=None)

need(hashlib.sha256(BASE.read_bytes()).hexdigest()==BASE_SHA,'base_adapter_changed')
spec=importlib.util.spec_from_file_location('partial_numeric_archive265_private_base',BASE)
_base=importlib.util.module_from_spec(spec);spec.loader.exec_module(_base)
_original_terminal=_base.terminal
def terminal(attempt,role):
    if role=='analysis':
        document=json.loads((Path(attempt)/'result.json').read_bytes())
        if document.get('kind')==KIND:return validate(document)
    return _original_terminal(attempt,role)
# This private module instance adds one explicitly checked analysis schema.
# No frozen file, shared imported adapter, Native role or prior result changes.
_base.terminal=terminal
root_identity=_base.root_identity
seal=_base.seal
verify=_base.verify
