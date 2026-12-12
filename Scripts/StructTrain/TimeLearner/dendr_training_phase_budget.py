"""Explicit candidate wall allocation inside the original 24-hour Train limit.

This module does not admit a runtime or change existing requests. Its profile
must be qualified with actual CLI stops, maximum export/cold import and F60
before a new immutable scientific worker may opt in.
"""
from copy import deepcopy
import math

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import require


def profile():
    """The same search ceiling for B/F/F1/F5; unused F60 time is not reclaimed."""
    return dict(kind='dendr_timelearner2_training_phase_budget', schema_version=1,
        profile_id='train24h-search21h-export2h-final1h-v1',
        total_seconds=86400, search_seconds=75600,
        startup_terminal_export_seconds=7200,
        training_process_seconds=82800, postrestore_process_seconds=3600,
        postrestore_internal_seconds=3300, postrestore_startup_export_seconds=300,
        automatic_retry=False, scientific_limits_increased=False)


def validate(value):
    require(type(value) is dict and value in (profile(), short_profile()) and
        all(type(value[k]) is int for k in (
            'schema_version', 'total_seconds', 'search_seconds',
            'startup_terminal_export_seconds', 'training_process_seconds',
            'postrestore_process_seconds', 'postrestore_internal_seconds',
            'postrestore_startup_export_seconds')) and
        value['automatic_retry'] is False and value['scientific_limits_increased'] is False and
        ('archive_close_seconds' not in value or type(value['archive_close_seconds']) is int),
        'training_phase_budget_unknown_or_changed_profile')
    return value


def short_profile():
    """Accepted 2-hour ceiling, including the final archive-closing reserve."""
    return dict(kind='dendr_timelearner2_training_phase_budget', schema_version=1,
        profile_id='short20k-search1h-export20m-final30m-archive10m-v1',
        total_seconds=7200, search_seconds=3600,
        startup_terminal_export_seconds=1200,
        training_process_seconds=4800, postrestore_process_seconds=1800,
        postrestore_internal_seconds=1500, postrestore_startup_export_seconds=300,
        archive_close_seconds=600,
        automatic_retry=False, scientific_limits_increased=False)


def _signed_input(job, kind):
    require(type(job) is dict and job.get('kind') == kind and
        job.get('sha256') == digest({k:v for k,v in job.items() if k != 'sha256'}),
        'training_phase_budget_input_job_digest_or_kind')


def training_job(job, policy):
    """Change only the declared search wall ceiling and the request digest."""
    validate(policy)
    _signed_input(job, 'timelearner_native_training_job')
    config = job['configuration']
    require(config['maximum_wall_seconds'] == 86400 and
        0 < config['composite_measurement']['maximum_group_wall_seconds'] <= policy['search_seconds'],
        'training_phase_budget_requires_original_24h_job')
    result = deepcopy(job)
    result['configuration']['maximum_wall_seconds'] = float(policy['search_seconds'])
    result['sha256'] = digest({k:v for k,v in result.items() if k != 'sha256'})
    return result


def postrestore_job(job, policy):
    """Retain source, two-pass schedule and tick budget; reserve outer overhead."""
    validate(policy)
    _signed_input(job, 'timelearner_native_postrestore_probe_job')
    require(job.get('passes') == 2 and job.get('restoration_pair') is True and
        job['maximum_wall_seconds'] == 21600,
        'training_phase_budget_requires_original_two_pass_postrestore')
    result = deepcopy(job)
    result['maximum_wall_seconds'] = float(policy['postrestore_internal_seconds'])
    result['sha256'] = digest({k:v for k,v in result.items() if k != 'sha256'})
    return result


def _elapsed(start, now):
    require(type(start) in (int, float) and type(now) in (int, float) and
        math.isfinite(start) and math.isfinite(now) and now >= start,
        'training_phase_budget_invalid_monotonic_clock')
    return now-start


def training_process_timeout(policy, start, now):
    """Outer limit includes CLI startup, search, terminal selection and export."""
    validate(policy)
    remaining = policy['training_process_seconds']-_elapsed(start, now)
    require(remaining >= 1, 'training_phase_budget_no_time_for_training_process')
    return remaining


def postrestore_admission(policy, start, now, *, references_complete):
    """Never start F60 with merely one second left or reclaim unused reserves."""
    validate(policy)
    require(type(references_complete) is bool, 'training_phase_budget_reference_flag')
    remaining = policy['total_seconds']-_elapsed(start, now)
    if not references_complete:
        return dict(status='not_run_original_references_incomplete',
            admitted=False, maximum_wall_seconds=None, remaining_seconds=remaining)
    if remaining < policy['postrestore_process_seconds']+policy.get('archive_close_seconds', 0):
        return dict(status='not_run_insufficient_reserved_final_wall_budget',
            admitted=False, maximum_wall_seconds=None, remaining_seconds=remaining)
    return dict(status='admitted', admitted=True,
        maximum_wall_seconds=policy['postrestore_process_seconds'], remaining_seconds=remaining)
