"""Declare a matched Classic/Ns comparison after a measured integer bracket.

This changes search declarations only. Both attempts start from the same cold
model, keep their own fresh references and use identical finite limits. Native
preflight, actual factor application and complete-history analysis remain separate.
"""
from copy import deepcopy
import re

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import require
from .native_pipeline_worker import validate_job


def declare_pair(source_job, run_prefix, *, candidate_limit=32, probe_limit=480,
                 length_proposals=8):
    validate_job('train', source_job)
    require(type(run_prefix) is str and
            re.fullmatch('[A-Za-z][A-Za-z0-9_-]{1,70}', run_prefix),
            'ns_length_pair_run_prefix')
    require(all(type(v) is int and v > 0 for v in
                (candidate_limit, probe_limit, length_proposals)) and
            length_proposals <= candidate_limit <= 512,
            'ns_length_pair_finite_limits')
    configuration = source_job['configuration']
    model, search = configuration['model'], configuration['search']
    require(source_job['owner_class'] == 'NNeuronTimeLearner' and
            configuration['schema_version'] == 9 and
            model['branch'] is False and model['normalization'] == 'N0' and
            len(model['inputs']) == 4 and
            source_job['optional_modes']['sync_capacitance_trim'] == 0 and
            search.get('maximum_n0_length_proposals', 0) == 0,
            'ns_length_pair_requires_unchanged_Classic_Ns_source')
    repeats = search['n0_candidate_repeats']
    # Reserve exploration, one fresh selected-state restoration per adjustable
    # input, and a fresh all-input pass. This is a declared upper-work allowance,
    # not proof that the native controller will exhaust or complete these phases.
    required = 2*repeats*(candidate_limit+1)*(len(model['inputs'])-1)+len(model['inputs'])
    groups = configuration['composite_measurement']['attempt_limits']['maximum_groups']
    require(repeats >= 2 and required <= probe_limit and
            probe_limit+configuration['maximum_reference_probes'] <= groups,
            'ns_length_pair_probe_or_composite_group_limits')
    cases = []
    for role, proposals in (('baseline', 0), ('geometry'+str(length_proposals), length_proposals)):
        job = deepcopy(source_job)
        cfg = job['configuration']
        cfg['run_id'] = run_prefix+'/'+role
        cfg['search']['maximum_candidates_per_input'] = candidate_limit
        cfg['search']['maximum_probes'] = probe_limit
        if proposals:
            cfg['search']['maximum_n0_length_proposals'] = proposals
        job['sha256'] = digest({k:v for k,v in job.items() if k != 'sha256'})
        validate_job('train', job)
        cases.append(dict(role=role, maximum_n0_length_proposals=proposals,
                          job_sha256=job['sha256'], job=job))
    comparable = []
    for case in cases:
        job = deepcopy(case['job']); job.pop('sha256')
        job['configuration'].pop('run_id')
        job['configuration']['search'].pop('maximum_n0_length_proposals', None)
        comparable.append(job)
    require(comparable[0] == comparable[1], 'ns_length_pair_undeclared_difference')
    return dict(kind='timelearner_declared_Classic_Ns_length_comparison', schema_version=1,
        source_job_sha256=source_job['sha256'], cases=cases,
        candidate_limit=candidate_limit, probe_limit=probe_limit,
        original_candidate_limit=search['maximum_candidates_per_input'],
        original_probe_limit=search['maximum_probes'],
        mathematical_target='CapturedPerInput',
        common_initial_graph_expected=True, native_initial_graph_verified=False,
        required_native_positive_control='real extra synapse at first Classic input',
        required_policy_application_check='native codec readback and measured proposal history',
        source_training_observations_imported=False,
        threshold_selection_performed=False, training_performed=False,
        scientific_verdict=None)
