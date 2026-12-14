"""Read a complete P7 batch and retain every outcome; no model calls.

This module checks observations. Native execution and the sealed P6 lineage
are admitted separately by Analyze-Server15RobustnessBatch.py.
"""
import copy
import json
import re

from robustness_batches import batches
from robustness_execution_plan import make_plan
from robustness_window_reader import audit_group, audit_window


def need(value, reason):
    if not value:
        raise ValueError('P7_batch_reader_'+reason)


def identifier(value):
    need(type(value) is str and re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_-]{0,159}', value), 'identifier')
    return value


def declaration(condition, binding, plan, partition, corpus, locked):
    need(condition.get('kind') == 'axone_robustness_window_batch_configuration' and
         type(condition.get('schema_version')) is int and condition['schema_version'] == 1 and
         condition.get('runtime_execution_allowed') is True and
         condition.get('data_root') == r'E:\Nmsdk-AxoneTimeLearner-Data', 'bound_condition')
    if 'accounted_parent_catalog' in condition:
        from accounted_parent_catalog import reference_contract
        reference_contract(condition['accounted_parent_catalog'])
    retained = type(binding.get('schema_version')) is int and binding['schema_version'] == 2 and binding.get('evidence_kind') == 'retained_main_composite'
    postcal = type(binding.get('schema_version')) is int and binding['schema_version'] == 3 and binding.get('evidence_kind') == 'retained_postcal_partial'
    need(binding.get('kind') == 'axone_robustness_frozen_parent_binding' and
         type(binding.get('schema_version')) is int and (binding['schema_version'] == 1 or retained or postcal) and
         binding.get('source_family') in ('P4', 'P5') and
         identifier(binding['model_id']) == condition['model_id'] and
         identifier(condition['id']) == binding['model_id']+'__'+identifier(condition['batch_id']), 'parent_identity')
    if retained:
        from retained_p7_parent import shape
        shape(binding)
        ref=binding['retained_parent_evidence']['completed_main_catalog']
        if ref.get('kind') == 'axone_accounted_frozen_parent_catalog_reference':
            need(condition.get('accounted_parent_catalog') == ref,'same_accounted_composite_reference')
    if postcal:
        from retained_postcal_p7_parent import shape
        shape(binding)
    need(type(binding.get('span_ms')) is int and binding['span_ms'] in (25, 50, 100, 200, 480) and
         binding['span_ms'] == plan['span_ms'] == corpus['span_ms'], 'duration')
    need(plan == make_plan(corpus, condition['corpus_record']), 'full_execution_plan')
    expected = batches(plan)
    expected['execution_plan_record'] = condition['plan_record']
    need(partition == expected and plan['corpus_record'] == condition['corpus_record'], 'full_partition')
    need(type(condition.get('group_indices')) is list and condition['group_indices'] and
         all(type(i) is int and 0 <= i < len(plan['groups']) for i in condition['group_indices']) and
         all(type(condition.get(k)) is int for k in ('samples', 'root_windows')), 'integer_batch_inventory')
    selected = [b for b in partition['batches'] if b['id'] == condition['batch_id']]
    need(len(selected) == 1 and all(condition[k] == selected[0][k]
         for k in ('group_indices', 'samples', 'root_windows')), 'whole_declared_batch')
    for key in ('classifier_accepted_before_test', 'diagnostic_evaluation'):
        need(type(locked.get(key)) is bool, 'classifier_role_type')
    need(type(binding.get('classifier_accepted_before_test')) is bool and
         binding['classifier_accepted_before_test'] is locked['classifier_accepted_before_test'] and
         locked['diagnostic_evaluation'] is not locked['classifier_accepted_before_test'], 'classifier_role')
    return [plan['groups'][i] for i in selected[0]['group_indices']]


def records(folder, study):
    need(type(study.get('artifacts')) is list and study['artifacts'], 'artifact_list')
    result = {}
    for record in study['artifacts']:
        name = record['path']
        need(type(name) is str and re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+', name)
             and name != 'study.json' and name not in result, 'artifact_name_or_duplicate')
        path = folder/name
        need(path.is_file() and not path.is_symlink() and not path.is_junction(), 'artifact_file_or_alias')
        result[name] = record
    need({p.name for p in folder.iterdir()} == {'study.json', *result} and
         (folder/'study.json').is_file() and not (folder/'study.json').is_symlink() and
         not (folder/'study.json').is_junction(), 'exact_artifact_inventory')
    return result


def audit_batch(folder, study, condition, binding, plan, partition, corpus, locked,
                evaluation_archive, codec, canonical, event_class):
    groups = declaration(condition, binding, plan, partition, corpus, locked)
    need(study.get('kind') == 'axone_robustness_window_batch_observation' and
         type(study.get('schema_version')) is int and study['schema_version'] == 1 and
         study.get('complete') is True and not study.get('failure') and
         all(study.get(k) is False for k in ('training_performed', 'calibration_performed', 'classification_calculated')) and
         study.get('id') == condition['id'] and study.get('model_id') == binding['model_id'] and
         study.get('batch_id') == condition['batch_id'] and study.get('parent_source_family') == binding['source_family'] and
         study.get('classifier_accepted_before_test') is locked['classifier_accepted_before_test'] and
         study.get('diagnostic_evaluation') is locked['diagnostic_evaluation'], 'complete_study_scope')
    artifacts = records(folder, study)
    used = set()

    def payload(record):
        need(artifacts.get(record['path']) == record and record['path'] not in used, 'artifact_binding_or_reuse')
        used.add(record['path'])
        need(type(record['raw_bytes']) is int and 0 < record['raw_bytes'] <= 64*1024**2, 'metadata_size')
        return codec.payload(folder, record)

    def document(name):
        matches = [artifacts[k] for k in (name, name+'.zlib') if k in artifacts]
        need(len(matches) == 1, 'required_document:'+name)
        return json.loads(payload(matches[0]))

    need(document('condition.json') == condition and document('parent-binding.json') == binding and
         document('parent-evaluation-archive.json') == evaluation_archive and
         document('parent-pre-test-lock.json') == locked, 'executed_input_copies')
    windows = [(g, w) for g in groups for w in g['windows']]
    rows = study.get('index')
    need(type(rows) is list and len(rows) == len(windows) == condition['root_windows'] and
         type(study.get('actual_windows')) is int and study['actual_windows'] == len(windows) and
         type(study.get('actual_samples')) is int and study['actual_samples'] == condition['samples'], 'window_coverage')
    checked = []
    for row, (group, window) in zip(rows, windows):
        need(row['id'] == window['id'] and row['group_id'] == group['id'] and row['window'] == window, 'window_order')
        physical = json.loads(payload(row['physical']))
        trace = row['trace']
        need(artifacts.get(trace['path']) == trace and trace['path'] not in used, 'trace_binding_or_reuse')
        used.add(trace['path'])
        value = corpus
        pointer = window['source_isi_pointer']
        need(pointer.startswith('/') and '~' not in pointer, 'source_pointer')
        for token in pointer[1:].split('/'):
            value = value[int(token)] if type(value) is list else value[token]
        checked.append(audit_window(folder, row, physical, locked, value, codec, canonical,
                                    event_class, condition['id']))
    need(used == set(artifacts) and sum(r['samples'] for r in checked) == condition['samples'], 'complete_consumption')
    outcomes = []
    offset = 0
    for group in groups:
        count = len(group['windows'])
        outcome = audit_group(group, checked[offset:offset+count])
        outcome.update(group_id=group['id'], phase=group['phase'], group_declaration=copy.deepcopy(group))
        outcomes.append(outcome)
        offset += count
    return {'kind': 'axone_robustness_batch_waveform_analysis', 'schema_version': 1,
            'batch_complete': True, 'model_id': binding['model_id'], 'batch_id': condition['batch_id'],
            'span_ms': binding['span_ms'], 'source_family': binding['source_family'],
            'classifier_accepted_before_test': locked['classifier_accepted_before_test'],
            'diagnostic_evaluation': locked['diagnostic_evaluation'], 'threshold': locked['threshold'],
            'actual_windows': len(checked), 'actual_samples': sum(r['samples'] for r in checked),
            'all_declared_groups_and_artifacts_consumed': True,
            'native_execution_admitted_by_this_component': False,
            'decision_signal': 'lt_output_same_as_P6', 'groups': outcomes,
            'windows': [{'id': r['window_id'], 'samples': r['samples'],
                         'artifact_verification': r['artifact_verification'],
                         'terminal_right_censored': r['terminal_right_censored'],
                         'lt_and_neuron_output_waveforms_equal': r['lt_and_neuron_output_waveforms_equal']}
                        for r in checked]}
