"""Describe audited native search history without promoting a stopped model.

Candidate measurements, rejected trials, domain assessments and the actual
terminal graph are separate evidence. Neither a legal domain nor a terminal
parameter vector proves that a complete candidate measurement exists.
"""
from copy import deepcopy
from pathlib import Path

from .collector_provenance import _frozen
from .candidate_window_recovery_events import validate_candidate_window_recovery_event
from .candidate_window_recovery_ledger import FIELDS as RECOVERY_LEDGER_FIELDS
from .composite_source_evidence import keys
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import count, number, parse_json_bytes, require
from .native_pipeline_worker import audit_run_manifest


def _parameters(values, size):
    require(type(values) is list and len(values) == size, 'search_report_parameter_dimensions')
    for value in values:
        require(type(value) is dict and set(value) == {'length', 'synapses', 'resistance'} and
                count(value['length']) >= 1 and count(value['synapses']) >= 1 and
                number(value['resistance']) > 0, 'search_report_parameters')
    return deepcopy(values)


def _recovery_history(summary, size):
    """Preserve supplied delivery DATA without inventing missing actions.

    The full archive/primary join belongs to analyze_search_history's existing
    production audit. Wire validation here does not repeat that expensive audit
    or promote a producer's ledger into an independently complete attempt log.
    """
    ledger = summary.get('recovery_ledger')
    if ledger is None:
        return dict(recorded_recovery_deliveries=None, recovery_ledger_provenance=None)
    keys(ledger, RECOVERY_LEDGER_FIELDS, 'search_report_recovery_ledger_fields')
    require(ledger['kind'] == 'timelearner_candidate_window_recovery_ledger' and
            type(ledger['schema_version']) is int and ledger['schema_version'] == 1 and
            type(ledger['deliveries']) is list and ledger['producer_log_intact'] is True and
            ledger['independent_delivery_completeness_verified'] is False,
            'search_report_recovery_ledger_schema_or_claim')
    require(ledger['sha256'] == digest({k: v for k, v in ledger.items() if k != 'sha256'}),
            'search_report_recovery_ledger_digest')
    seen_events, seen_trials, seen_groups = set(), set(), set()
    for delivery in ledger['deliveries']:
        keys(delivery, {'event', 'runtime_plan'}, 'search_report_recovery_delivery_fields')
        event = delivery['event']
        transition = validate_candidate_window_recovery_event(event)
        _parameters(transition['full_parameters'], size)
        require(type(delivery['runtime_plan']) is dict,
                'search_report_recovery_runtime_plan')
        trial = (transition['run_id'], transition['trial_id'])
        require(event['event_id'] not in seen_events and trial not in seen_trials and
                event['group_id'] not in seen_groups, 'search_report_replayed_recovery_delivery')
        seen_events.add(event['event_id']);seen_trials.add(trial);seen_groups.add(event['group_id'])
    return dict(recorded_recovery_deliveries=deepcopy(ledger['deliveries']),
        recovery_ledger_provenance=deepcopy({k: v for k, v in ledger.items() if k != 'deliveries'}))


def _project_summary(summary, model):
    require(summary.get('kind') == 'native_training_state_summary' and
            type(summary.get('schema_version')) is int and summary['schema_version'] == 8,
            'search_report_requires_native_summary8')
    size = len(model['inputs'])
    require(size > 0 and model['normalization'] in ('N0', 'N1') and
            type(model['branch']) is bool and type(summary['search_history_retained']) is bool and
            type(summary['reference_complete']) is bool,
            'search_report_model_or_history')
    require(all(type(summary[key]) is list for key in
                ('candidates', 'resistance_domains', 'rejections', 'final_group_ids')),
            'search_report_history_arrays')
    retained = summary['search_history_retained']
    actual = _parameters(summary['actual_parameters'], size)
    candidates = []
    for value in summary['candidates']:
        index = count(value['input_index'])
        require(index < size, 'search_report_input_index')
        parameters = _parameters(value['full_parameters'], size)
        require(parameters[index] == value['parameters'] and
                number(value['timing_low']) <= number(value['timing_high']) and
                type(value['within_timing']) is bool and type(value['within_amplitude']) is bool,
                'search_report_candidate')
        number(value['amplitude_residual'])
        # Retain cost, capacitance witnesses and all other audited fields too.
        # A formatter must not erase a factor that distinguished two candidates.
        candidates.append(deepcopy(value))
    ids = [value['trial_id'] for value in candidates]
    require(len(ids) == len(set(ids)) and (retained or not candidates),
            'search_report_duplicate_or_unretained_candidates')
    matches = [value['trial_id'] for value in candidates if
               value['model_revision'] == summary['actual_model_revision'] and
               value['full_parameters'] == actual]
    domains = []
    for value in summary['resistance_domains']:
        index = count(value['input_index'])
        require(index < size and 0 < number(value['minimum_resistance']) <=
                number(value['maximum_resistance']), 'search_report_resistance_domain')
        geometry = _parameters(value['geometry'], size)
        domains.append(dict(input_index=index, base_model_revision=value['base_model_revision'],
            geometry=geometry, minimum_resistance=value['minimum_resistance'],
            maximum_resistance=value['maximum_resistance'],
            locked_by_shared_bank=value['locked_by_shared_bank']))
    return dict(topology='Branch' if model['branch'] else 'Classic',
        normalization=model['normalization'], input_count=size, anchor_index=size-1,
        outcome=summary['outcome'], reason=summary['reason'],
        actual_model_revision=summary['actual_model_revision'], actual_parameters=actual,
        reference_complete=summary['reference_complete'],
        candidate_history_retained=retained,
        actual_model_candidate_trial_ids=matches if retained else None,
        actual_model_matched_in_candidate_history=bool(matches) if retained else None,
        final_verification_group_ids=deepcopy(summary['final_group_ids']),
        producer_reported_search_probes=count(summary['search_probes']),
        producer_reported_edits=count(summary['applied_edits']),
        recorded_candidate_measurements=candidates,
        recorded_rejections=deepcopy(summary['rejections']),
        assessed_resistance_domains=domains, tolerances=deepcopy(summary['tolerances']),
        domain_assessments_are_not_presentations=True,
        attempt_total_independently_recounted=False,
        training_or_final_verification_verdict=None, scientific_verdict=None,
        **_recovery_history(summary, size))


def analyze_search_history(path, *, maximum_summary_bytes=64*1024**2):
    """Full production DATA audit, followed by a hash-bound summary projection.

    Summary9 retains its summary8 search transcript separately from the graph
    selected by terminal restoration. Other historical formats keep their own
    readers; no missing history is reconstructed from counters.
    """
    require(type(maximum_summary_bytes) is int and 0 < maximum_summary_bytes <= 1024**3,
            'search_report_invalid_summary_budget')
    path = Path(path).resolve(strict=True)
    manifest_raw, manifest_record = _frozen(path, 16*1024**2)
    manifest = parse_json_bytes(manifest_raw)
    require(manifest.get('operation') == 'train' and manifest.get('validity') == 'valid',
            'search_report_requires_auditable_training_run')
    proof = audit_run_manifest(path)
    require(proof.get('run_evidence_consistent') is True, 'search_report_run_audit_incomplete')
    records = {value['path']: value for value in manifest['artifacts']}

    def bound(relative, maximum):
        raw, record = _frozen(path.parent/relative, maximum)
        require(relative in records and
                all(record[key] == records[relative][key] for key in ('bytes', 'sha256')),
                'search_report_source_changed')
        return parse_json_bytes(raw), record

    execution, _ = bound('native/execution.json', 16*1024**2)
    name = execution['package_path']
    require(name in ('train_stopped_state.json', 'train_learned_state.json'),
            'search_report_terminal_package')
    summary, summary_record = bound('native/'+name.replace('_state.json', '_summary.json'),
                                    maximum_summary_bytes)
    job, _ = bound('input/job.json', 16*1024**2)
    require(summary['actual_model_revision'] == execution['model_revision'] and
            summary['outcome'] == execution['training_outcome'], 'search_report_terminal_binding')
    if summary.get('schema_version') == 9:
        from .terminal_search_report import project_terminal_search_summary
        result = project_terminal_search_summary(summary, job['configuration']['model'])
        result = {key: value for key, value in result.items() if key not in ('kind', 'schema_version')}
        report_version = 3
    else:
        result = _project_summary(summary, job['configuration']['model'])
        report_version = 2
    _, after = _frozen(path, 16*1024**2)
    require(after == manifest_record, 'search_report_manifest_changed')
    # Summary9 already projects this explicit negative claim. Assemble it once
    # for both readers; the completed DATA audit does not attest a native run.
    result['native_execution_attested'] = False
    return dict(kind='timelearner_native_search_history_report', schema_version=report_version,
        source_manifest=manifest_record, source_summary=summary_record,
        source_run_execution=manifest['execution'], source_run_validity=manifest['validity'],
        runtime_fingerprint=manifest['runtime_fingerprint'], data_audit=proof,
        **result)
