"""Declare optional measured C search without inventing effective C0 values.

The original model, references, tolerances and budgets stay unchanged. Native
construction, C0 capture, region ownership and integration checks still decide
whether the declaration is executable. This module grants no live admission.
"""
from copy import deepcopy

from .capacitance_policy import audit_capacitance_search_policy
from .composite_configuration import project_training_configuration
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import number, require


def declare_job(original, run_id, factor):
    from .native_pipeline_worker import validate_job

    validate_job('train', original)
    require(type(run_id) is str and bool(run_id.strip()), 'capacitance_factor_run_id')
    require(type(factor) is dict and set(factor) == {
        'kind', 'schema_version', 'enabled', 'maximum_relative_change', 'search'},
        'capacitance_factor_fields')
    require(factor['kind'] == 'timelearner_capacitance_search_factor' and
            type(factor['schema_version']) is int and factor['schema_version'] == 1 and
            type(factor['enabled']) is bool, 'capacitance_factor_schema')
    view = project_training_configuration(original['configuration'])
    require(view['schema_version'] in (1, 2) and
            not {'capacitance_history', 'capacitance_search'}.intersection(view),
            'capacitance_factor_requires_unchanged_C_off_source')
    limit = number(factor['maximum_relative_change'])
    if factor['enabled']:
        require(0 < limit < 1, 'capacitance_factor_relative_change')
        audit_capacitance_search_policy(factor['search'],
            maximum_relative_change=limit, configuration=view['search'])
        require(factor['search']['minimum_scale'] < 1 or factor['search']['maximum_scale'] > 1,
                'capacitance_factor_has_no_effective_search_range')
    else:
        require(limit == 0 and factor['search'] is None, 'capacitance_off_has_unused_factors')

    job = deepcopy(original)
    config = job['configuration']
    config['run_id'] = run_id
    if factor['enabled']:
        if 'base_schema_version' in config:
            config['base_schema_version'] = 4
        elif config['schema_version'] == 9:
            config['terminal_base_schema_version'] = 4
        else:
            config['schema_version'] = 4
        config['capacitance_history'] = dict(record=True, maximum_relative_change=limit)
        config['capacitance_search'] = deepcopy(factor['search'])
        # Native base4 requires the explicit repeat count even when base1 used
        # its implicit value. Preserve that value when upgrading the codec.
        config['search'].setdefault('n0_candidate_repeats', 1)
    job['sha256'] = digest({key: value for key, value in job.items() if key != 'sha256'})
    validate_job('train', job)
    return job


def main(argv=None):
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--factor', required=True, type=Path)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    job = declare_job(json.loads(args.source.read_bytes()), args.run_id,
                      json.loads(args.factor.read_bytes()))
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(job, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(prepared=True, job_sha256=job['sha256'],
        effective_C0_not_invented=True, native_admission_pending=True,
        scientific_verdict=None)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
