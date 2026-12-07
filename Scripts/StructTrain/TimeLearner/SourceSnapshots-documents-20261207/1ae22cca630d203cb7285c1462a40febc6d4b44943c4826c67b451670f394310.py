"""Declare the explicit stock Gen/PSI block and audit its recorded controls.

No scheduling, model execution or property assignment belongs to this module.
Declaration and numerical fixture checks never attest native execution. Real
application controls must pass the production run/primary auditors separately.
"""
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import re
import struct

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import load, number, require

PROFILE_FAMILY_INTERVENTION = 'fast3_to_stock_gen_psi_v1'
TOPOLOGIES = ('Classic', 'Branch')
VARIANTS = ('Gen', 'Preinh2_5', 'Preinh10_0')
CLASSES = {'Gen': 'NSPNeuronGen', 'Preinh2_5': 'NSPNeuronGenPreinh2_5',
           'Preinh10_0': 'NSPNeuronGenPreinh10_0'}
COEFFICIENTS = {'Gen': 0., 'Preinh2_5': 2.5, 'Preinh10_0': 10.}
SOURCE_CLASS = 'TLNativeFast3F2000_Neuron'
SOURCE_PROFILE_SHA256 = '83a9d0aaa4ca8276db68193305269f7ad5f9938a8d6dbf076b5c1d7ef5821c21'
SOURCE_FILE_SHA256 = {
    'Classic': '2c0d43da2d05be9c329f800905b2b6e23f12cb9f2c62c4ea678984fd49132533',
    'Branch': '72bb8e6f717e71112a31a3b456c2c61ffd9c0c21fa40d8ae16990b17894f26ae',
}
CASE_IDS = tuple(f'{t}-Rs-{v}-2000Hz' for t in TOPOLOGIES for v in VARIANTS)
BODY = re.compile(r'\$\.(?:Soma[1-9][0-9]*|Dendrite[1-9][0-9]*_[1-9][0-9]*)')


def _sha(value):
    require(type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value) is not None,
            'stock_psi_invalid_sha256')
    return value


def _label(value):
    require(type(value) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{1,63}', value) is not None,
            'stock_psi_invalid_attempt_id')
    return value


def _signed(value):
    result = deepcopy(value)
    result.pop('sha256', None)
    result['sha256'] = digest(result)
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'stock_psi_duplicate_source_key')
        result[key] = value
    return result


def _source(job, topology):
    """Only the declared schema9/base8/window2/fast3 source family is supported."""
    from .native_pipeline_worker import validate_job
    require(topology in TOPOLOGIES and type(job) is dict, 'stock_psi_source_topology')
    require(type(job.get('schema_version')) is int and job['schema_version'] == 1,
            'stock_psi_training_job_schema')
    c = job.get('configuration')
    require(type(c) is dict and type(c.get('schema_version')) is int and c['schema_version'] == 9 and
            type(c.get('terminal_base_schema_version')) is int and c['terminal_base_schema_version'] == 8,
            'stock_psi_configuration_requires_schema9_base8')
    validate_job('preflight', job)
    m = c['model']
    require(type(m['schema_version']) is int and m['schema_version'] == 2 and
            m['branch'] is (topology == 'Branch') and m['neuron_class'] == SOURCE_CLASS and
            m['normalization'] == 'N1' and type(m['frequency_hz']) is int and m['frequency_hz'] == 2000,
            'stock_psi_source_model_contract')
    require(m['initial_isi'] == [.01, .08, .16, .24] and m['initial_threshold'] == 100. and
            m['inputs'] == [dict(attachment=1, synapses=1, resistance=86e6)]*4 and
            m['inhibition'] == [] and m['allow_muted_input_baseline'] is False,
            'stock_psi_source_initial_conditions')
    require(m['neuron_structure_mode'] == 2 and m['maximum_cable_length'] == 256 and
            m['allocated_cable_lengths'] == ([1] if topology == 'Branch' else [1]*4) and
            job['calculate_mode'] == 0 and job['structure_build_mode'] == 1,
            'stock_psi_source_build_contract')
    require(job['profile_archives'] and len(job['profile_archives']) == 1 and
            job['profile_archives'][0].get('sha256') == SOURCE_PROFILE_SHA256,
            'stock_psi_source_profile_contract')
    policy = c['composite_measurement']['candidate_window_policy']
    require(type(policy['schema_version']) is int and policy['schema_version'] == 2 and
            policy['policy_id'] == 'declared-native-envelope-window-v2' and
            policy['coordinate_mode'] == 'declared_native_frame_interval' and
            policy['maximum_feature_terms'] == 4096,
            'stock_psi_source_window_contract')
    require(c['search']['maximum_candidates_per_input'] == 8 and c['search']['maximum_probes'] == 160 and
            c['search']['maximum_edits'] == 1280 and c['search']['maximum_sweeps'] == 1 and
            c['maximum_model_seconds'] == 10000 and c['maximum_wall_seconds'] == 32400 and
            c['search']['tolerances'] == dict(amplitude_absolute=1e-5, amplitude_relative=0., sync=.02) and
            c['terminal_selection'] == dict(schema_version=1, maximum_wall_seconds=30),
            'stock_psi_source_search_contract')
    require('capacitance_search' not in c and 'capacitance_history' not in c and
            c['duration'] == 1.8 and c['maximum_samples'] == 3605 and c['maximum_sample_gap'] == .0005,
            'stock_psi_source_observation_contract')
    return c


def declare_matrix(source_bytes, attempt_id, *, profile_family_intervention,
                   expected_source_file_sha256):
    """Return six signed jobs and a declaration-only intervention report.

    Callers explicitly bind ORIGINAL file bytes, not an already changed job.
    The public SOURCE_FILE_SHA256 identifies the inspected fr1621 copies; a new
    approved source requires its own explicit hashes and this same source
    contract. No profile archive or native result is manufactured here.
    """
    require(profile_family_intervention == PROFILE_FAMILY_INTERVENTION,
            'stock_psi_explicit_profile_family_intervention_required')
    _label(attempt_id)
    require(type(source_bytes) is dict and type(expected_source_file_sha256) is dict and
            set(source_bytes) == set(expected_source_file_sha256) == set(TOPOLOGIES),
            'stock_psi_source_population')
    jobs, sources, source_signature = {}, {}, None
    for topology in TOPOLOGIES:
        raw = source_bytes[topology]
        require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() ==
                _sha(expected_source_file_sha256[topology]), 'stock_psi_source_file_changed')
        original = json.loads(raw, object_pairs_hook=_unique_object)
        c = _source(original, topology)
        signature = deepcopy(original)
        signature.pop('sha256'); signature.pop('owner_class')
        signature['configuration'].pop('run_id')
        for key in ('branch', 'allocated_cable_lengths'):
            signature['configuration']['model'].pop(key)
        require(source_signature is None or signature == source_signature,
                'stock_psi_source_pair_has_other_factors')
        source_signature = signature
        sources[topology] = dict(original_file_sha256=hashlib.sha256(raw).hexdigest(),
            original_job_sha256=original['sha256'], original_configuration_sha256=digest(c),
            original_neuron_class=c['model']['neuron_class'],
            original_profile_archives_sha256=digest(original['profile_archives']),
            original_profile_archive_sha256=SOURCE_PROFILE_SHA256)
        for variant in VARIANTS:
            case_id = f'{topology}-Rs-{variant}-2000Hz'
            job = deepcopy(original)
            job['configuration']['run_id'] = attempt_id+'/'+case_id
            job['configuration']['model']['neuron_class'] = CLASSES[variant]
            job['profile_archives'] = []
            job = _signed(job)
            from .native_pipeline_worker import validate_job
            validate_job('preflight', job); validate_job('train', job)
            # A complete source projection prevents an accidental second factor.
            projection = deepcopy(job); projection.pop('sha256')
            projection['profile_archives'] = original['profile_archives']
            projection['configuration']['model']['neuron_class'] = c['model']['neuron_class']
            projection['configuration']['run_id'] = c['run_id']
            require(projection == {k:v for k,v in original.items() if k != 'sha256'},
                    'stock_psi_undeclared_intervention')
            jobs[case_id] = job
    report = dict(kind='timelearner_stock_gen_psi_matrix_declaration', schema_version=1,
        attempt_id=attempt_id, source_original=sources,
        profile_family_intervention=dict(id=profile_family_intervention,
            source_neuron_class=SOURCE_CLASS, source_capacity_F=2.5e-10, source_dissociation_s=.002,
            stock_capacity_F=1e-9, stock_dissociation_s=.005,
            changes_common_to_all_six_cases=True,
            prior_fast3_run_is_not_a_matched_stock_Gen_baseline=True,
            stock_image_policy='resolve_builtin_images_from_exact_frozen_CreateClassSamples'),
        cases=[dict(case_id=name, job_sha256=jobs[name]['sha256'],
                    neuron_class=jobs[name]['configuration']['model']['neuron_class'],
                    coefficient=COEFFICIENTS[name.split('-')[2]],
                    profile_archives=[], role='matched_base' if '-Gen-' in name else 'scientific_condition')
               for name in CASE_IDS],
        supported_versions=dict(training_job=1, configuration=9, terminal_base=8,
                                native_model_spec=2, candidate_window_policy=2),
        declaration_only=True, effective_model_verified=False, native_execution_verified=False,
        training_certificate_verified=False, scientific_verdict=None)
    return jobs, _signed(report)


def application_probe_jobs(job):
    """Eight existing cold probes; two repeated whole bursts per input selector."""
    from .native_characterization import prepare_job
    _stock_job(job)
    return {f'input{i}-repeat{r}': prepare_job(job, i,
                job['configuration']['run_id']+f'/application/input{i}/repeat{r}', maximum_wall_seconds=900)
            for i in range(4) for r in range(2)}


def _stock_job(job):
    from .native_pipeline_worker import validate_job
    validate_job('preflight', job)
    c = job['configuration']; m = c['model']
    require(type(job['schema_version']) is int and job['schema_version'] == 1 and
            c['schema_version'] == 9 and c['terminal_base_schema_version'] == 8 and
            m['schema_version'] == 2 and m['frequency_hz'] == 2000 and m['normalization'] == 'N1' and
            len(m['inputs']) == 4 and job['profile_archives'] == [] and m['inhibition'] == [],
            'stock_psi_job_contract')
    matches = [v for v in VARIANTS if CLASSES[v] == m['neuron_class']]
    require(len(matches) == 1, 'stock_psi_unknown_stock_class')
    return matches[0], m['branch']


def _nodes(identity):
    require(type(identity) is dict and identity.get('kind') == 'semantic_model_identity' and
            type(identity.get('schema_version')) is int and identity['schema_version'] == 2 and
            identity.get('valid') is True and identity.get('diagnostics') == [] and
            identity.get('sha256') == digest(identity['model']), 'stock_psi_invalid_identity')
    rows = identity['model']['nodes']
    require(type(rows) is list and all(type(n) is dict and type(n.get('path')) is str for n in rows),
            'stock_psi_invalid_nodes')
    result = {n['path']:n for n in rows}
    require(len(result) == len(rows) and '$' in result, 'stock_psi_duplicate_or_missing_root')
    return result


def _scalar(node, key):
    prop = node['parameters'][key]
    require(prop['binding'] is False, 'stock_psi_bound_parameter:'+key)
    d = prop['data']; value = d['value']
    if d['type'] == 'binary64':
        require(type(value) is str and re.fullmatch(r'[0-9a-f]{16}', value), 'stock_psi_binary64:'+key)
        return number(struct.unpack('>d', bytes.fromhex(value))[0])
    if d['type'] in ('signed_integer', 'unsigned_integer'):
        require(type(value) is str and re.fullmatch(r'-?(?:0|[1-9][0-9]*)', value), 'stock_psi_integer:'+key)
        require(d['type'] != 'unsigned_integer' or int(value) >= 0, 'stock_psi_integer:'+key)
        return int(value)
    if d['type'] == 'boolean':
        require(type(value) is bool, 'stock_psi_boolean:'+key)
        return value
    require(d['type'] == 'utf8' and type(value) is str, 'stock_psi_scalar_type:'+key)
    return value


def audit_initial_identity(identity, variant, *, branch):
    """Scalar/inventory data checks; graph/binding/integration audit is separate."""
    require(variant in VARIANTS and type(branch) is bool, 'stock_psi_variant_or_topology')
    nodes = _nodes(identity); root = nodes['$']; enabled = variant != 'Gen'
    membrane = 'NPMembraneBio'+(variant if enabled else '')
    synapse = 'NPSynapseBio'+(variant if enabled else '')
    require('$.LTZone' in nodes, 'stock_psi_ltzone_missing')
    require(root['class'] == CLASSES[variant] and _scalar(root, 'UseElementDefaults') is False and
            _scalar(root, 'LTMembraneClassName') == '' and _scalar(root, 'MembraneCapacity') == 0. and
            _scalar(root, 'MembraneClassName') == membrane and
            _scalar(nodes['$.LTZone'], 'Threshold') == 100., 'stock_psi_root_or_threshold_readback')
    parts = {f'$.Soma{i}' for i in range(1, 2 if branch else 5)}
    parts |= {f'$.Dendrite{i}_1' for i in range(1, 2 if branch else 5)}
    require({p for p in nodes if BODY.fullmatch(p)} == parts, 'stock_psi_initial_body_inventory')
    for node in nodes.values():
        require(node['frequency_hz'] == '2000' and _scalar(node, 'TimeStep') == 2000,
                'stock_psi_effective_frequency')
    for path in parts:
        require(nodes[path]['class'] == membrane, 'stock_psi_membrane_class')
        for role in ('Exc', 'Inh'):
            require(path+'.'+role+'Synapse1' in nodes and path+'.'+role+'Channel' in nodes,
                    'stock_psi_role_missing')
            sy = nodes[path+'.'+role+'Synapse1']; ch = nodes[path+'.'+role+'Channel']
            require(sy['class'] == synapse and _scalar(sy, 'UsePresynapticInhibition') is enabled and
                    _scalar(sy, 'InhibitionCoeff') == COEFFICIENTS[variant], 'stock_psi_synapse_factor')
            for key, expected in dict(Resistance=86e6, SecretionTC=.001, DissociationTC=.005,
                                      TypicalPulseDuration=.001, PulseAmplitude=1., UsePulseSignal=True).items():
                require(_scalar(sy, key) == expected, 'stock_psi_synapse_physics:'+key)
            for key, expected in dict(Capacity=1e-9, Resistance=1e7, RestingResistance=1e7, FBResistance=1e7).items():
                require(_scalar(ch, key) == expected, 'stock_psi_channel_physics:'+key)
    return dict(kind='timelearner_stock_psi_initial_readback', schema_version=1,
        model_revision=identity['sha256'], variant=variant, branch=branch,
        membranes_checked=len(parts), synapses_checked=2*len(parts),
        data_consistency_verified=True, native_execution_verified=False, scientific_verdict=None)


def _normalized_model(identity, variant):
    result = deepcopy(identity['model'])
    suffix = variant if variant != 'Gen' else ''
    aliases = {CLASSES[variant]:'NSPNeuronGen', 'NPMembraneBio'+suffix:'NPMembraneBio',
               'NPSynapseBio'+suffix:'NPSynapseBio'}
    for node in result['nodes']:
        node['class'] = aliases.get(node['class'], node['class'])
        for key, prop in node['parameters'].items():
            data = prop['data']
            if key.endswith('ClassName') and data['type'] == 'utf8':
                data['value'] = aliases.get(data['value'], data['value'])
            # Remove PSI only on the expected synapse role, never arbitrary nodes.
            if node['class'] == 'NPSynapseBio' and key == 'UsePresynapticInhibition':
                data['value'] = False
            if node['class'] == 'NPSynapseBio' and key == 'InhibitionCoeff':
                data['value'] = '0000000000000000'
    return result


def compare_initial_triplet(identities, *, branch):
    require(type(identities) is dict and set(identities) == set(VARIANTS), 'stock_psi_triplet_population')
    readbacks = {v:audit_initial_identity(identities[v], v, branch=branch) for v in VARIANTS}
    base = _normalized_model(identities['Gen'], 'Gen')
    require(all(_normalized_model(identities[v], v) == base for v in VARIANTS),
            'stock_psi_other_effective_factor_changed')
    return dict(kind='timelearner_stock_psi_triplet_comparison', schema_version=1,
        branch=branch, readbacks=readbacks, declared_PSI_delta_only=True,
        data_consistency_verified=True, native_execution_verified=False, scientific_verdict=None)


def _audited_run(manifest_path, job, operation):
    """Linux contained production run, original job and primary closure binding."""
    from .native_pipeline_worker import audit_run_manifest
    path = Path(manifest_path).resolve(strict=True)
    report = audit_run_manifest(path)
    manifest = load(path); root = path.parent
    require(type(manifest['schema_version']) is int and manifest['schema_version'] == 4 and
            manifest['operation'] == operation and manifest['execution'] == 'completed' and
            manifest['validity'] == 'valid' and report['run_evidence_consistent'] is True and
            load(root/'input/job.json') == job and load(root/'native/job.json') == job,
            'stock_psi_run_scope_or_job_changed')
    return root, manifest


def audit_preflight(manifest_path, job):
    variant, branch = _stock_job(job)
    root, manifest = _audited_run(manifest_path, job, 'preflight')
    identity = load(root/'native/initial-state.json')['identity']
    report = audit_initial_identity(identity, variant, branch=branch)
    report.update(run_manifest_sha256=manifest['sha256'], run_manifest_consistency_checked=True,
                  runtime_fingerprint=manifest['runtime_fingerprint'], native_preflight_audit_checked=True)
    return identity, report


def _waveform_metrics(gen, psi, psi_repeat, gen_repeat):
    require(len(gen) == len(psi) == len(psi_repeat) == len(gen_repeat) > 1, 'stock_psi_waveform_population')
    effect = repeat_error = 0.
    for rows in zip(gen, psi, psi_repeat, gen_repeat):
        require(len({len(r) for r in rows}) == 1 and len(rows[0]) >= 3, 'stock_psi_waveform_channels')
        numeric = [[number(v) for v in row] for row in rows]
        require(all(row[:2] == numeric[0][:2] for row in numeric), 'stock_psi_waveform_grid_or_stimulus')
        a,b,c,d = numeric
        effect = max(effect, *(abs(x-y) for x,y in zip(a[2:],b[2:])))
        repeat_error = max(repeat_error, *(abs(x-y) for x,y in zip(b[2:],c[2:])),
                           *(abs(x-y) for x,y in zip(a[2:],d[2:])))
    threshold = max(1e-12, 10*repeat_error)
    return dict(maximum_soma_difference=effect, maximum_repeat_difference=repeat_error,
                comparison_threshold=threshold, numerical_response_difference=effect > threshold)


def audit_dynamic_controls(jobs, manifests, *, preflight_manifests):
    """Audit all 48 real control runs before deriving the waveform comparison.

    Only Linux contained run-manifest4 is admitted here. This remains portable
    evidence consistency; the coordinator must retain independent process/runtime
    provenance and cannot turn synthetic fixtures into execution attestation.
    A missing effect returns factor_effect_unconfirmed, never classifier failure.
    """
    require(type(jobs) is dict and type(manifests) is dict and type(preflight_manifests) is dict and
            set(jobs) == set(manifests) == set(preflight_manifests) == set(CASE_IDS), 'stock_psi_control_cases')
    data, identities, bindings, preflights = {}, {}, {}, {}
    runtimes = {topology:set() for topology in TOPOLOGIES}
    for name in CASE_IDS:
        variant, branch = _stock_job(jobs[name])
        require(name == f'{"Branch" if branch else "Classic"}-Rs-{variant}-2000Hz', 'stock_psi_control_case_name')
        expected_identity, preflights[name] = audit_preflight(preflight_manifests[name], jobs[name])
        runtimes['Branch' if branch else 'Classic'].add(preflights[name]['runtime_fingerprint'])
        probes = application_probe_jobs(jobs[name])
        require(type(manifests[name]) is dict and set(manifests[name]) == set(probes), 'stock_psi_control_population')
        data[name], bindings[name] = {}, {}
        for key, probe in probes.items():
            root, manifest = _audited_run(manifests[name][key], probe, 'probe')
            execution = load(root/'native/execution.json')
            require(execution['observation_complete'] is True and execution['model_unchanged'] is True,
                    'stock_psi_control_not_complete')
            identity = load(root/'native/initial-state.json')['identity']
            audit_initial_identity(identity, variant, branch=branch)
            require(identity == expected_identity, 'stock_psi_control_differs_from_preflight')
            require(name not in identities or identities[name] == identity, 'stock_psi_control_initial_graph_changed')
            identities[name] = identity
            with (root/'native/probe_trial_1.csv').open(newline='', encoding='utf8') as stream:
                rows = list(csv.reader(stream))
            require(rows[0] == ['time','stimulus']+['soma'+str(i) for i in range(1 if branch else 4)],
                    'stock_psi_control_trace_header')
            data[name][key] = [[number(float(v)) for v in row] for row in rows[1:]]
            bindings[name][key] = dict(run_manifest_sha256=manifest['sha256'], job_sha256=probe['sha256'])
            runtimes['Branch' if branch else 'Classic'].add(manifest['runtime_fingerprint'])
    require(all(len(values) == 1 for values in runtimes.values()), 'stock_psi_controls_runtime_changed')
    comparisons, static = {}, {}
    for topology in TOPOLOGIES:
        static[topology] = compare_initial_triplet({v:identities[f'{topology}-Rs-{v}-2000Hz'] for v in VARIANTS},
                                                  branch=topology == 'Branch')
        base = data[f'{topology}-Rs-Gen-2000Hz']
        for variant in VARIANTS[1:]:
            name = f'{topology}-Rs-{variant}-2000Hz'; current = data[name]
            comparisons[name] = {f'input{i}':_waveform_metrics(base[f'input{i}-repeat0'],
                current[f'input{i}-repeat0'], current[f'input{i}-repeat1'], base[f'input{i}-repeat1']) for i in range(4)}
    observed = all(r['numerical_response_difference'] for result in comparisons.values() for r in result.values())
    return _signed(dict(kind='timelearner_stock_psi_application_controls', schema_version=1,
        controls_checked=48, bindings=bindings, preflights=preflights,
        runtime_fingerprints={topology:next(iter(values)) for topology,values in runtimes.items()},
        static_triplets=static, comparisons=comparisons,
        status='factor_response_observed_in_checked_data' if observed else 'factor_effect_unconfirmed',
        data_consistency_verified=True, native_execution_verified=False,
        classification_assessed=False, training_certificate_verified=False, scientific_verdict=None))
