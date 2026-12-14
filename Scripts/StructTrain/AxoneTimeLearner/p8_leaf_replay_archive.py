"""Strict archival contract for the single closed760 detached-leaf D4."""
import hashlib
import json
from pathlib import Path
from p8_conduction_diagnostic_archive import actor,read,record,natural

ATTEMPT='p8-d4-n15-span50-r01-hetero-leaf-replay-01'
ORIGIN=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-leaf760-two-stream-01')
ROOT='2fb878010afa896637ef57e4e36e27550563aebb'
BIN='6bee4637a57835610e08f5caa771c2af3accbbb2'
FP='f8c4f4fe6e8282d3f559d265365db768829338afce4506e9a3362ccba7fde1ca'
KEY='6da9765da02ae81b2507424e951c953fbaa549d0830825074c260586c532406f'
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'
CONFIG=dict(bytes=7595,sha256='4d5953a94b586e24d2c02609751e1c141304b96f55710f184c36fa151bb6a2d9')
READING=dict(bytes=21113,sha256='b07842ba05359527bde3b877a124800e1fb30ec4b8a8fde266b74838eccbc050')
GIB=1024**3


def need(value,reason):
    if not value:raise ValueError('p8_leaf_replay_archive_'+reason)


def terminal(attempt):
    attempt=Path(attempt);envelope=read(attempt/'result.json');proof=read(attempt/'verification.json')
    need(envelope['kind']=='axone_P8_detached_leaf_D4_case' and envelope['schema_version']==1 and
        envelope['attempt_id']==ATTEMPT and envelope['origin']==str(ORIGIN) and envelope['execution_node']=='AQUA3060',
        'single_original_D4_scope')
    need(proof['complete'] is proof['finished'] is proof['Native_executed'] is proof['first_claim_consumed'] is True and
        proof['producer_root']==ROOT and proof['producer_bin']==BIN and proof['runtime_fingerprint']==FP and
        all(proof[k] is False for k in ('full_training_executed','Cal_executed','Test_executed','numerical_equivalence_attested',
            'model_calculation_attested','causal_mechanism_established','full_P8_accepted')),'execution_gate_not_semantic_authority')
    owner,_,_=actor(attempt/'controller',9428,'134415434732202873',
        r'Local\AxoneWorker-dd8af5ce-8d02-4479-b587-b63396f32a8c',4*GIB,32,5400)
    native,identity,request=actor(attempt/'native-gate/process',17580,'134415435247272173',
        r'Local\TimeLearner-5372bf3d-7eec-43bc-84e0-dad7efb4da7c',2*GIB,16,3600)
    need(native==proof['native_process'] and native['cooperative_capture']=='completed' and
        native['runtime_provenance']=='loaded_files_captured' and proof['resource_report']['first_stop'] is None,'actual_complete_capture')
    context=attempt/'execution-context';source=read(context/'source.json')
    need(source['root_commit']==ROOT and source['bin_commit']==BIN and len(source['files'])==5,'original760_source_descriptor')
    for row in source['files']:
        need(record(context/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all_original_executed_source_bytes')
    need(record(context/'configuration.json')==CONFIG,'exact_published759_configuration')
    config=read(context/'configuration.json');claim=read(attempt/'first-native-claim.json')
    need(record(attempt/'first-native-claim.json')=={k:proof['first_claim'][k] for k in ('bytes','sha256')},'same_consumed_claim_bytes')
    runtime=read(context/'runtime.json');spec=read(attempt/'gate-specification.json')
    need(request['runtime']==runtime and runtime['runtime_fingerprint']==FP==identity['runtime_fingerprint']==claim['runtime_fingerprint'] and
        claim['producer_root']==ROOT and claim['producer_bin']==BIN and
        claim['physical_execution_sha256']==config['physical_execution_sha256']==KEY and
        claim['physical_definition']==config['physical_definition'] and claim['configuration']==CONFIG and
        hashlib.sha256(json.dumps(claim['physical_definition'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY,
        'exact_D4_physical_identity')
    need(all(claim[k] is False for k in ('original_scientific_claim_reused','automatic_retry_allowed','full_training_allowed','Cal_allowed','Test_allowed')) and
        claim['private_inputs']==spec['data_inputs'] and len(spec['data_inputs'])==8 and spec['expected_test_ids']==[ID] and
        spec['schema_version']==8 and spec['maximum_wall_seconds']==3600 and
        spec['process_limits']==dict(memory_bytes=2*GIB,maximum_processes=16) and spec['cooperative_runtime_capture'] is True and
        spec['artifact_directories']=={},'finite_conditional_pair_without_training_or_retries')
    for row in spec['data_inputs']:
        relative=Path(row['path']).relative_to(ORIGIN)
        need(record(attempt/relative)=={k:row[k] for k in ('bytes','sha256')} and
            record(attempt/'native-gate/native-inputs'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all_private_and_delivered_inputs')
    gate=read(attempt/'native-gate/result.json')
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    need(gate==proof['gate'] and gate['assertion_status']=='passed' and gate['validity']=='valid' and
        audit_junit(attempt/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_passing_D4_protocol')
    before=read(attempt/'native-gate/data-inputs-before.json');after=read(attempt/'native-gate/data-inputs-after.json')
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'unchanged_input_collector_records')
    for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
        need(record(attempt/'runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'all_twenty_runtime_assets')
    process=attempt/'native-gate/process';ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=17580,
        creation_filetime=identity['creation_filetime'])
    mappings=read(process/'loaded-files.json')
    need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack') and
        len(mappings)==native['observed_module_files']==45 and read(process/'partial-loaded-files.json')==mappings and
        all(row in mappings for row in read(process/'boundary-loaded-files.json')),'actual_loaded_module_capture')
    summary=read(attempt/'native-gate/native/P8ConductionLeafReplayDiagnostic/study.json')
    need(summary['kind']=='axone_p8_detached_leaf_replay' and summary['schema_version']==1 and summary['complete'] is summary['models_executed'] is True and
        summary['baseline_A_equivalent'] is summary['B_executed'] is summary['two_condition_comparison_interpretable'] is True and
        all(summary[k] is False for k in ('Train_executed','Cal_executed','Test_executed','source_packet_reconstructed_from_events',
            'causal_mechanism_established','full_P8_accepted')),'actual_two_complete_D4_conditions')
    audit=attempt/'independent-reading';checked=read(audit/'verification.json');detail=read(audit/'independent-reading.json')
    need(record(audit/'independent-reading.json')==READING and checked['complete'] is True and
        checked['producer_root']=='cdf2390a90c4a842f5b784c883e5991f535e3ef5' and
        checked['actual_executed_condition_scalars_read']==900030 and checked['full_input_binary64_values_verified']==60002 and
        checked['baseline_A_equivalent'] is checked['B_executed'] is checked['original_primary_unchanged'] is True and
        detail['baseline_A_equivalent'] is detail['B_executed'] is True and len(detail['conditions'])==2 and
        detail['conditions'][0]['differing_binary64_scalars']==0 and
        natural(read(audit/'reader-owner.json')),'closed762_full_independent_reading')
    for name,row in read(audit/'original-primary-inventory.json').items():
        need(record(attempt/name)==row,'every_original_member_preserved')
    return dict(role='native',process_closure='bound_windows_job_closed',complete=True,validity='valid',assertion_status='passed',
        execution_node='AQUA3060',execution_scope='P8_detached_leaf_D4_two_streams_only',models_executed=True,
        independent_reading_complete=True,baseline_A_equivalent=True,B_executed=True,full_training_executed=False,
        Cal_executed=False,Test_executed=False,causal_mechanism_established=False,full_P8_accepted=False,scientific_verdict=None)
