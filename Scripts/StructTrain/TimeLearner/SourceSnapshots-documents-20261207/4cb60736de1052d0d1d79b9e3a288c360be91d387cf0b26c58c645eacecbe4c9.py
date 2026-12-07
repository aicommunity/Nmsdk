"""Declare a finite followup to an audited Classic/Rs cold search.

This changes operational budgets only. It imports no learned state, reference,
threshold or observation. Actual native construction and the consumed history
must be checked separately; a declaration is never a convergence certificate.
"""
from copy import deepcopy
import re

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import require


FIELDS = {'kind', 'schema_version', 'maximum_candidates_per_input',
          'maximum_probes', 'maximum_wall_seconds', 'maximum_total_primary_bytes'}


def declare_job(original, run_id, factor):
    from .native_pipeline_worker import validate_job

    validate_job('train', original)
    require(type(factor) is dict and
            ((factor.get('schema_version') == 1 and set(factor) == FIELDS) or
             (factor.get('schema_version') == 2 and set(factor) == FIELDS | {'maximum_group_wall_seconds'})) and
            factor['kind'] == 'timelearner_resistance_search_budget' and
            type(factor['schema_version']) is int and factor['schema_version'] in (1, 2),
            'rs_budget_factor_schema')
    require(type(run_id) is str and re.fullmatch('[A-Za-z][A-Za-z0-9_/-]{1,119}', run_id),
            'rs_budget_run_identity')
    values = {k: factor[k] for k in FIELDS - {'kind', 'schema_version'}}
    require(all(type(v) is int and v > 0 for v in values.values()), 'rs_budget_finite_integers')
    config = original['configuration']; search = config['search']; model = config['model']
    require(original['owner_class'] == 'NNeuronTimeLearner' and
            config['schema_version'] == 9 and model['branch'] is False and
            model['normalization'] == 'N1' and
            len(model['inputs']) == 4 and search['maximum_sweeps'] == 1 and
            search.get('capacitance_search') is None and config.get('capacitance_search') is None and
            original['optional_modes']['sync_capacitance_trim'] == 0,
            'rs_budget_requires_Classic_M4_Rs_C_off_single_sweep_source')
    measurement = config['composite_measurement']; limits = measurement['attempt_limits']
    candidates = values['maximum_candidates_per_input']; probes = values['maximum_probes']
    # One fresh anchor/input pair per exploration or restoration, then all M
    # final measurements. Recovery may consume additional work. These are
    # admission allowances, not a prediction of the number of completed probes.
    required = 2*(candidates+1)*(len(model['inputs'])-1)+len(model['inputs'])
    require(search['maximum_candidates_per_input'] < candidates <= 512 and
            max(required, search['maximum_probes']) <= probes and
            probes+config['maximum_reference_probes'] <= limits['maximum_groups'],
            'rs_budget_candidate_probe_or_group_allowance')
    require(config['maximum_wall_seconds'] <= values['maximum_wall_seconds'] <= 72000 and
            measurement['maximum_total_primary_bytes'] <= values['maximum_total_primary_bytes'] <= 1024**3,
            'rs_budget_wall_or_primary_allowance')
    if factor['schema_version'] == 2:
        require(type(factor['maximum_group_wall_seconds']) is int and
                measurement['maximum_group_wall_seconds'] < factor['maximum_group_wall_seconds'] <= values['maximum_wall_seconds'],
                'rs_budget_group_wall_allowance')
    result = deepcopy(original); declared = result['configuration']
    declared['run_id'] = run_id
    declared['search']['maximum_candidates_per_input'] = candidates
    declared['search']['maximum_probes'] = probes
    declared['maximum_wall_seconds'] = values['maximum_wall_seconds']
    declared['composite_measurement']['maximum_total_primary_bytes'] = values['maximum_total_primary_bytes']
    if factor['schema_version'] == 2:
        declared['composite_measurement']['maximum_group_wall_seconds'] = factor['maximum_group_wall_seconds']
    result['sha256'] = digest({k: v for k, v in result.items() if k != 'sha256'})
    validate_job('train', result)
    return result
