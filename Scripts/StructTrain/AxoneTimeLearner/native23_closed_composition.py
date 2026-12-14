"""Join all frozen Native23 cases and closed-process evidence without replay.

This component does not verify physical archive hashes or settle disk quantity.
The operational reader must do both, bind the external kernel witness and retain
the original failed/partial documents. Complete accounting is not full P8.
"""
from pathlib import PurePosixPath
import xml.etree.ElementTree as ET

from Scripts.StructTrain.AxoneTimeLearner.native23_calibration_reading import audit_native_cal_case
from Scripts.StructTrain.AxoneTimeLearner.native23_own_feedback_case_reading import audit_case
from Scripts.StructTrain.AxoneTimeLearner.readiness21_closed_reading import capture_binding, junit_reading
from Scripts.StructTrain.AxoneTimeLearner.scoped_native_process_reading import audit_process_binding
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json

PROJECTION = (
    'ExcludesOtherRecipientsTargetsForEveryRoster', 'RejectsUndeclaredTestRow',
    'RejectsTargetAsItsOwnFoil', 'RejectsDuplicatePhysicalTicks',
    'RejectsRepeatedPacketUnderAnotherId', 'RejectsIncompletePacket',
    'RejectsReorderedCommonFoils', 'RejectsDuplicateRecipient',
    'RejectsMissingDurableSink', 'RejectsMissingOriginalObservationReader',
    'RejectsIncompleteCharacterizationBudget', 'RejectsNonfiniteThresholdBounds')
CALIBRATION = (
    'OneRecipientUsesTheSamePrimaryCalProjection', 'TwoRecipientsShareOneActualWindow',
    'FourRecipientsPreserveEveryPrimaryProjection', 'EightRecipientsKeepSeparateThresholdDecisions',
    'SixteenRecipientsRetainOnePrimaryMatrixAtATime', 'MissingWholeRootResetFailsBeforeCalculation',
    'StoredObservationMutationCannotSelectAThreshold', 'OmittingAPhysicalRecipientFailsBeforeMutation')
OWN_FEEDBACK = (
    'ReceiverDrivenFeedbackNeedsNoTeacherRoster',
    'ActiveReceiverFeedbackCausesPhysicalDelayUpdatesWithoutTeacher',
    'TwoActiveReceiversKeepTheirOwnMeasuredFeedbackAndUpdates')
SUITES = ('AxoneArborCalibrationProjection', 'AxoneArborThresholdCalibrationCheck',
          'AxoneArborInterleavedTrainingCheck')
GROUPS = ('pure_projection', 'joint_calibration', 'own_feedback')
EXPECTED = tuple(suite+'.'+name for suite,names in zip(SUITES,(PROJECTION,CALIBRATION,OWN_FEEDBACK)) for name in names)


def need(value, reason):
    if not value:
        raise ValueError('native23_composition_'+reason)


def declaration(policy):
    need(policy['expected_test_ids'] == list(EXPECTED) and
         policy['test_groups'] == {group:[suite+'.'+name for name in names]
            for group,suite,names in zip(GROUPS,SUITES,(PROJECTION,CALIBRATION,OWN_FEEDBACK))}, 'exact_23_roster')
    need(policy['native_limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16,
                                       maximum_wall_seconds=28800), 'native396_limits')
    need(policy['compiled_test_root'] == '9475c9f5406d809cd0c29889cdd97baacafb2674' and
         policy['compiled_test_pulse'] == '7e24d4f51883000d89be211dd0a5af9cdea19ef5' and
         policy['compiled_test_bin'] == '27ff560bdefb4a0a8a59b607efb66f64ffefc3c3' and
         policy['compiled_base_root'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c', 'compiled_design')
    need(policy['automatic_native_retry_allowed'] is False and policy['full_P8_accepted'] is False and
         policy['potential_units'] == 'arbitrary_model_units', 'retained_scope')
    return list(EXPECTED)


def junit_cases(path):
    """Keep every observed case, including failed, duplicate and skipped cases."""
    path_size = path.stat().st_size if path.exists() else None
    need(path_size is None or path_size <= 64*1024**2, 'junit_size')
    result = {}
    try:
        cases = ET.parse(path).getroot().iter('testcase')
        for case in cases:
            name = case.get('classname','')+'.'+case.get('name','')
            row = dict(status=case.get('status'), result=case.get('result'),
                       failures=[item.text or '' for item in case.findall('failure')],
                       errors=[item.text or '' for item in case.findall('error')],
                       skipped=case.find('skipped') is not None)
            row['finished'] = row['status']=='run' and row['result']=='completed' and not row['skipped']
            row['passed'] = row['finished'] and not row['failures'] and not row['errors']
            result.setdefault(name,[]).append(row)
        error = None
    except (OSError, ET.ParseError) as failure:
        error = str(failure)
    return dict(rows=result, parse_error=error, observed=sum(map(len,result.values())),
                missing=sorted(set(EXPECTED)-set(result)), unexpected=sorted(set(result)-set(EXPECTED)),
                duplicates=sorted(name for name,rows in result.items() if len(rows)!=1))


def safe_member(value):
    need(type(value) is str and value and '\\' not in value and ':' not in value and '\0' not in value,
         'artifact_relative_path')
    path = PurePosixPath(value)
    need(not path.is_absolute() and all(part not in ('','.','..') for part in value.split('/')),
         'artifact_relative_path')
    return path


def audit_cases(policy, file_names, load_json, load_csv, junit, *, native_runtime_profile=False,
                unbound_cal_tree=False):
    """Names are relative to native-gate/native, from the verified full inventory."""
    declaration(policy)
    need(type(native_runtime_profile) is bool, 'native_runtime_profile')
    need(type(unbound_cal_tree) is bool and (not unbound_cal_tree or native_runtime_profile),
         'unbound_cal_tree_scope')
    need(type(file_names) is list and len(set(file_names))==len(file_names) and
         callable(load_json) and callable(load_csv), 'artifact_roster')
    by_case = {name:[] for name in EXPECTED}
    unassigned = []
    for name in file_names:
        path = safe_member(name)
        parts = path.parts
        key = '.'.join(parts[:2])
        if len(parts)!=3 or key not in by_case:
            unassigned.append(name)
        else:
            by_case[key].append(parts[2])
    results = []
    for full_name in EXPECTED:
        suite,name = full_name.split('.')
        files = sorted(by_case[full_name])
        rows = junit['rows'].get(full_name,[])
        original = rows[0] if len(rows)==1 else None
        row = dict(test_id=full_name, original_junit=original,
                   actual_file_count=len(files), physical_reading_complete=False,
                   available_evidence_reading_complete=False,
                   native_assertion_passed=original['passed'] if original else None)
        prefix = suite+'/'+name+'/'
        try:
            if suite==SUITES[0]:
                need(not files, 'projection_has_unexpected_artifacts')
                reading = dict(complete=True, evidence_scope='cpp_junit_only',
                               physical_model_observations_available=False)
            elif suite==SUITES[1]:
                options = dict(soma_channels=2,bind_soma_images=True) if native_runtime_profile else {}
                if unbound_cal_tree:options['composite_revision'] = True
                reading = audit_native_cal_case(name,files,lambda f:load_json(prefix+f),**options)
            else:
                options = dict(native_delay_rounding=True) if native_runtime_profile else {}
                reading = audit_case(name,files,lambda f:load_json(prefix+f),lambda f:load_csv(prefix+f),**options)
            row.update(reading=reading,available_evidence_reading_complete=reading['complete'],
                       physical_reading_complete=reading['complete'] and reading.get('physical_binding_complete',True))
        except (ValueError, KeyError, TypeError, IndexError, OSError, ArithmeticError) as error:
            row['physical_reading_error'] = type(error).__name__+': '+str(error)
        # A missing JUnit case is not "not executed" merely because it has no files.
        row['execution_evidence'] = ('completed_cpp_case' if original and original['finished'] else
                                     'partial_artifacts_without_completed_case' if files else
                                     'execution_not_established')
        row['own_control_expectations_met'] = row.get('reading',{}).get('all_control_expectations_met')
        results.append(row)
    all_cpp = (junit['parse_error'] is None and not junit['missing'] and not junit['unexpected'] and
               not junit['duplicates'] and all(row['native_assertion_passed'] is True for row in results))
    physical = not unassigned and all(row['physical_reading_complete'] for row in results)
    controls = all(row['own_control_expectations_met'] is True for row in results if row['test_id'].split('.')[0]==SUITES[2])
    return dict(complete=True, accounting_complete=True, cases=results, declared_cases=23,
                available_evidence_reading_complete=all(row['available_evidence_reading_complete'] for row in results),
                original_cpp_assertions_all_passed=all_cpp, physical_reading_complete=physical,
                own_feedback_controls_all_met=controls, unassigned_artifacts=sorted(unassigned),
                all_case_expectations_met=all_cpp and physical and controls,
                scientific_classification_evaluated=False, full_P8_accepted=False,
                models_executed_by_reader=False, raw_hashes_verified_by_this_component=False)


def audit_lifecycle(policy, records, *, witness, gate_directory, source_root, junit_path):
    """Bind externally observed PID/FILETIME, original records and retained capture."""
    expected = declaration(policy)
    runtime = records['runtime']
    projected = runtime_content_identity(runtime)
    need(runtime['runtime_identity']==projected and
         runtime['runtime_fingerprint']==digest_json(projected)==policy['runtime_fingerprint'], 'runtime_identity')
    need(runtime['source_closure']['root']['head']==policy['compiled_base_root'], 'base_source_closure')
    need(witness['kind']=='axone_independent_native_kernel_witness' and witness['schema_version']==1 and
         witness['attempt_id']==policy['attempt_id'] and witness['runtime_fingerprint']==policy['runtime_fingerprint'] and
         witness['observed_from_live_kernel_handle'] is True, 'external_kernel_witness')
    process,identity = records['process'],records['identity']
    binding = audit_process_binding(process,identity,records['request'],records['specification'],runtime,
        expected_test_ids=expected,expected_pid=witness['pid'],expected_creation_filetime=witness['creation_filetime'],
        gate_directory=gate_directory,source_root=source_root,runtime_manifest_path=policy['runtime_manifest']['path'],
        native_limits=policy['native_limits'])
    flags = 0x2000|0x200|0x8
    for limits in (records['limits_before'],records['limits_after']):
        need({key:limits[key] for key in ('flags','memory_bytes','maximum_processes')}==
             dict(flags=flags,memory_bytes=6*1024**3,maximum_processes=16), 'actual_job_limits')
    try:
        capture = capture_binding(process,identity,records['ready'],records['ack'],records['boundary'],records['loaded'],runtime)
    except (ValueError, KeyError, TypeError, OSError) as error:
        capture = dict(complete=False,error=type(error).__name__+': '+str(error))
    junit = junit_reading(junit_path,expected,audit_junit)
    document = records['document']
    need(document['kind']=='axone_server15_native_gate' and document['finished'] is True and
         document['expected_cases']==23 and document['selected_test_id'] is None and
         document['partition']=='all' and document['execution_node']=='AQUA3060' and
         document['native_launch_consumed'] is True and document['full_P8_accepted'] is False,
         'original_terminal_scope')
    need(document['native_process']==process and document['runtime_fingerprint']==runtime['runtime_fingerprint'],
         'original_process_record')
    consistent = None
    if junit['complete']:
        need(document.get('gate',{}).get('inventory')==junit['inventory'], 'producer_junit_inventory')
        passed = junit['all_tests_passed']
        consistent = ((process['execution'],process['returncode'])==('completed',0) if passed else
                      (process['execution'],process['returncode'])==('process_error',1))
        need(document['native_checks_passed'] is passed, 'original_native_assertion_status')
    return dict(complete=True,process_binding=binding,capture=capture,junit=junit,
                original_native_checks_passed=document['native_checks_passed'],
                original_models_executed=document['models_executed'],execution_junit_consistent=consistent,
                engineering_process_accepted=bool(document['complete'] and capture['complete'] and
                    junit['complete'] and junit['all_tests_passed'] and consistent),
                archive_integrity_verified_by_this_component=False,quantity_verified_by_this_component=False,
                physical_cases_read_by_this_component=False,full_P8_accepted=False)
