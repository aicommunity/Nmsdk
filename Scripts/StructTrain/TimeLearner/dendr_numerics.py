"""Read-only numerical admission, independently derived from actual graph DATA.

A rejected explicit step is a numerical finding. Missing/unsupported evidence,
process failure, timeout and export errors cannot authorize another frequency.
Only the pulse-synapse equations actually used by this study are admitted here.
"""
import math
from pathlib import Path


def integration_bounds(identity):
    from .domain_evidence import _property
    from .model_identity import canonical_model_sha256 as digest
    from .native_evidence import require
    require(identity['valid'] is True and identity['diagnostics'] == [] and
            identity['sha256'] == digest(identity['model']), 'dendr_numerics_model_identity')
    model = identity['model']; nodes = {n['path']:n for n in model['nodes']}
    require(len(nodes) == len(model['nodes']), 'dendr_numerics_duplicate_nodes')
    def sources(path, prop):
        return [b for b in model['bindings'] if b['target'] == path+':'+prop]
    def conductance(path):
        require(path in nodes, 'dendr_numerics_missing_synapse')
        node = nodes[path]
        require(not sources(path, 'WeightInput') and _property(node, 'UsePulseSignal') is True and
                _property(node, 'UsePresynapticInhibition') is False, 'dendr_numerics_unsupported_synapse_drive')
        frequency = int(node['frequency_hz'])
        secretion, dissociation, resistance, weight = [_property(node, k) for k in
            ('SecretionTC', 'DissociationTC', 'Resistance', 'Weight')]
        require(frequency > 0 and secretion > 0 and dissociation > 0 and resistance > 0 and weight >= 0,
                'dendr_numerics_invalid_synapse_parameters')
        alpha, beta = 1/(secretion*frequency), 1/(dissociation*frequency)
        require(0 < alpha < 2 and 0 < beta < 2, 'dendr_numerics_unsupported_synapse_discretization')
        maximum = 1. if alpha <= 1 and beta <= 1 else alpha/(1-max(abs(1-alpha), abs(1-beta)))
        return maximum/resistance*weight
    channels = []
    for path, node in nodes.items():
        fields = {'Capacity', 'Resistance', 'RestingResistance', 'FBResistance', 'UseAverageSynapsis'}
        if not fields <= set(node['parameters']):continue
        bindings = sources(path, 'SynapticInputs'); values = []
        for binding in bindings:
            require(binding['kind'] == 'property_pointer' and binding['source'].endswith(':Output'),
                    'dendr_numerics_unsupported_conductance_binding')
            values.append(conductance(binding['source'].rsplit(':', 1)[0]))
        total = sum(values)
        if values and _property(node, 'UseAverageSynapsis'):total /= len(values)
        capacity = _property(node, 'Capacity'); frequency = int(node['frequency_hz'])
        resistances = [_property(node, k) for k in ('Resistance', 'RestingResistance', 'FBResistance')]
        require(capacity > 0 and frequency > 0 and all(r > 0 for r in resistances),
                'dendr_numerics_invalid_channel_parameters')
        gains = [(1+total*r)**2/(capacity*r*frequency) for r in resistances]
        require(all(math.isfinite(g) and g >= 0 for g in gains), 'dendr_numerics_nonfinite_gain')
        # Native channel paths omit the leading root marker.
        channels.append(dict(path=path.removeprefix('$.'), capacity_f=capacity, frequency_hz=frequency,
            resistances_ohm=resistances, maximum_conductance=total, maximum_step_gain=max(gains),
            strictly_stable_bound=max(gains) < 2))
    require(bool(channels), 'dendr_numerics_missing_channels')
    return channels


def audit(directory, job):
    from .native_pipeline_worker import validate_job, _artifact_records, COMMON_EXECUTION, EXECUTION_FIELDS
    from .terminal_execution_evidence import EXTRA_FIELDS, audit_terminal_execution
    from .native_evidence import load, require
    from .model_identity import canonical_model_sha256 as digest
    from .native_model_spec import audit_initial_threshold
    directory = Path(directory).resolve(strict=True); validate_job('preflight', job)
    execution = load(directory/'execution.json'); initial = load(directory/'initial-state.json')
    for record in (execution, initial):
        require(record['sha256'] == digest({k:v for k,v in record.items() if k != 'sha256'}),
                'dendr_numerics_evidence_digest')
    require(set(execution) == COMMON_EXECUTION | EXECUTION_FIELDS['preflight'] | EXTRA_FIELDS and
            execution['kind'] == 'timelearner_native_numerical_admission_execution' and
            execution['schema_version'] == 6 and execution['execution'] == 'completed' and
            execution['job_sha256'] == job['sha256'] and load(directory/'job.json') == job and
            execution['evaluation_verdict'] is None, 'dendr_numerics_execution_scope')
    names = _artifact_records(directory, execution)
    audit_terminal_execution(execution, directory, names, mode='preflight', job=job)
    require(names == {'job.json', 'initial-state.json'} and execution['model_ticks'] == 0 and
            execution['model_time_begin'] == execution['model_time_end'] and
            execution['training_started'] is False and execution['controller_state'] in ('idle', 'not_created') and
            execution['reference_probes'] == execution['observed_probes'] == 0,
            'dendr_numerics_started_calculation_or_training')
    require(initial['kind'] == 'native_training_initial_state' and initial['schema_version'] in (1, 2) and
            initial['training_started'] is False and initial['dynamics_checkpoint'] is False and
            initial['configuration_sha256'] == digest(job['configuration']) and
            initial['identity']['sha256'] == execution['model_revision'], 'dendr_numerics_initial_state')
    if initial['schema_version'] == 2:
        require(initial['graph_scope'] == 'uncommitted_private_preview' and initial['owner_graph_unchanged'] is True and
                initial['source_profile'] == job['configuration']['stimulus_profile'] and
                execution['controller_state'] == 'not_created', 'dendr_numerics_private_preview_scope')
    inputs = job['configuration']['model']['inputs']; expected = [dict(length=p['attachment'], synapses=p['synapses'],
        resistance=p['resistance']) for p in inputs]
    require(initial['parameters'] == expected, 'dendr_numerics_initial_parameters')
    audit_initial_threshold(job['configuration']['model'], initial['identity'])
    channels = integration_bounds(initial['identity']); by_path = {c['path']:c for c in channels}
    integration = execution['integration']
    require(set(integration) == {'valid', 'reason', 'channels'} and type(integration['valid']) is bool,
            'dendr_numerics_integration_schema')
    failing = [c for c in channels if not c['strictly_stable_bound']]
    require(integration['valid'] is (not failing) and
            integration['reason'] == ('' if not failing else 'channel_step_not_certified_strictly_stable'),
            'dendr_numerics_native_and_independent_bounds_disagree')
    reported = set()
    for row in integration['channels']:
        require(set(row) == {'path', 'maximum_conductance', 'maximum_step_gain'} and
                row['path'] in by_path and row['path'] not in reported, 'dendr_numerics_reported_channel')
        reported.add(row['path']); actual = by_path[row['path']]
        require(actual['strictly_stable_bound'] and all(math.isclose(row[k], actual[k], rel_tol=1e-12, abs_tol=1e-14)
                for k in ('maximum_conductance', 'maximum_step_gain')), 'dendr_numerics_channel_coefficient_disagrees')
    require(failing or reported == set(by_path), 'dendr_numerics_incomplete_admissible_scan')
    require(all(c['frequency_hz'] == execution['frequency_hz'] == job['configuration']['model']['frequency_hz']
                for c in channels), 'dendr_numerics_actual_frequency')
    return dict(kind='dendr_timelearner2_numerical_admission', schema_version=1,
        numerical_status='inadmissible' if failing else 'admissible', model_revision=execution['model_revision'],
        frequency_hz=execution['frequency_hz'], channels=channels, failing_channels=failing,
        all_actual_coefficients_independently_derived=True, model_ticks=0, scientific_trains=0,
        graph_scope=initial.get('graph_scope', 'constructed_learner_model'),
        neural_training_admitted=False, scientific_verdict=None)


def run_case(job_path, runtime_path, output, *, monitor=None):
    from .contained_runner import execute
    from .native_evidence import load, require
    from .native_pipeline_worker import validate_job
    from .native_cli import inspect_native_cli
    from .process_runner import verify_runtime
    from .runtime import applied_loader_environment, file_record
    from .generated_metadata import write_json_record
    from .operational_diagnostics import permits_positive_audit
    job_path = Path(job_path).resolve(strict=True); before = file_record(job_path); job = load(job_path)
    validate_job('preflight', job); runtime = load(Path(runtime_path).resolve(strict=True)); verify_runtime(runtime)
    output = Path(output).absolute(); output.mkdir()
    write_json_record(output/'cli.json', inspect_native_cli(runtime, ['numerical-admission']), output_root=output)
    arguments = ['--app-ini', runtime['app_ini']['path'], '--timelearner-numerical-admission', str(job_path),
                 '--timelearner-output', str(output/'native')]
    with applied_loader_environment(runtime):
        process = execute(runtime, arguments, Path(runtime['executable']['path']).parent, output/'process',
            maximum_wall_seconds=900, memory_bytes=2*1024**3, tasks=128,
            cooperative_capture=True, monitor=monitor)
    verify_runtime(runtime); require(file_record(job_path) == before, 'dendr_numerics_job_changed')
    require(process['execution'] == 'completed' and process['runtime_provenance'] == 'loaded_files_captured' and
            process['ownership_scope'] == 'bound_cgroup' and process['all_processes_closed'] is True,
            'dendr_numerics_native_process_not_verified')
    require(permits_positive_audit(output/'process', process.get('operational_diagnostics')),
            'dendr_numerics_operational_error')
    result = audit(output/'native', job)
    write_json_record(output/'independent-numerical-admission.json', result, output_root=output)
    return result
