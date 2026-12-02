"""Bind a real P5 outcome and P6 evaluation claim to an owned ten-worker slot."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from . import native_group_admission as common
from . import main_group_admission as control
from . import main_evaluation_claim as claims
from .main_execution_budget import guarded_selection, validate_limits
from .windows_group_reservation import load, need, private, record, write

SCOPE = 'local_evaluation_ten_workers_v1'
PROFILE = 'local-evaluation-ten-native-1GiB-v1'
PROTOCOL = 'P6-all-spans-local-m4-evaluation-v5'
PREFIX = 'P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/'
GIB = 1024**3


def recipe_valid(recipe, selected):
    need(type(selected) is str and recipe.get('kind') == 'axone_all_spans_local_m4_evaluation_contract' and
         recipe.get('protocol_id') == PROTOCOL and recipe.get('runtime_execution_allowed') is True and
         selected in recipe.get('expected_test_ids', []) and selected.startswith(PREFIX),
         'local_group_evaluation_recipe')


def condition_valid(recipe, config, selected, memory_bytes, wall_seconds):
    recipe_valid(recipe, selected); guarded_selection(recipe, config, selected)
    validate_limits(config['execution_limits'])
    need(config.get('group_resource_profile') == PROFILE and type(config.get('binding_version')) is int and
         config['binding_version'] == 3 and config['execution_limits']['maximum_memory_bytes'] == memory_bytes == GIB and
         config['execution_limits']['maximum_wall_seconds'] == wall_seconds,
         'local_group_explicit_resource_configuration_required')


def apply_resource_profile(config, control_admission):
    """Change execution metadata only; this helper does not grant admission."""
    value = deepcopy(config); validate_limits(value['execution_limits'])
    value['execution_limits']['maximum_memory_bytes'] = GIB
    value['execution_limits']['resource_rule'] += '-ten-worker-memory-v1'
    value.update(binding_version=3, group_resource_profile=PROFILE,
                 group_control_admission=deepcopy(control_admission))
    return value


def claim_binding(context):
    return {'case_id': context.config['id'],
            'native_pointer': {'manifest_sha256': context.parent['native']['pointer']['manifest']['sha256']},
            'archive': {'raw_sha256': context.entry['entry']['archive']['raw_sha256']}}


def binding_valid(binding_path, spec, seal, *, expected_condition=None):
    from . import run_all_span_local_evaluation_pipeline as pipeline
    binding_path = private(binding_path).resolve(strict=True); binding = load(binding_path)
    need(set(binding) == {'kind','schema_version','condition','primary_claim','capacity_ticket',
         'ten_control_pointer','training_native_pointer','training_archive_raw_sha256'} and
         binding['kind'] == 'axone_local_evaluation_group_slot_binding' and
         type(binding['schema_version']) is int and binding['schema_version'] == 1, 'local_group_binding_schema')
    source = private(spec['source_root']).resolve(strict=True); data = private(spec['data_root']).resolve(strict=True)
    condition_path = control.checked_record(binding['condition']); config = load(condition_path)
    need(condition_path.is_relative_to(source) and (expected_condition is None or
         condition_path == Path(expected_condition).resolve(strict=True)), 'local_group_condition_path_disagrees')
    condition_valid(load(spec['protocol']), config, spec['test_id'], spec['memory_bytes'], spec['wall_seconds'])
    # Reuse the complete individual pipeline validation, including all five
    # genuine decoder checks, exact fifty-case index, cold parent and raw graph.
    c = pipeline.context(SimpleNamespace(source_root=source, root_commit=spec['source_root_commit'],
        data_root=data, condition_id=config['id']))
    need(c.config == config and c.attempt == Path(spec['output']).name,
         'local_group_pipeline_attempt_or_configuration_disagrees')
    need(control.checked_record(binding['training_native_pointer']) == c.parent['native']['pointer_path'] and
         binding['training_archive_raw_sha256'] == c.entry['entry']['archive']['raw_sha256'],
         'local_group_training_outcome_disagrees')
    claim = control.checked_record(binding['primary_claim'])
    need(claim == claims.existing(pipeline.CLAIMS, config['id'], claim_binding(c), spec['source_root_commit'],
         c.attempt, protocol_id=PROTOCOL), 'local_group_primary_claim_disagrees')
    ticket = control.checked_record(binding['capacity_ticket'])
    need(ticket.is_relative_to(data/'Reservations/MainDisk'), 'local_group_capacity_ticket_scope')
    need(load(ticket)['attempt_id'] == c.attempt, 'local_group_capacity_attempt_disagrees')
    c.pool.admit(ticket, case_id=config['id'], root_commit=spec['source_root_commit'], storage_id=control.ARCHIVE,
        minimum_bytes=config['execution_limits']['maximum_primary_bytes']+GIB)
    ten = control.checked_record(binding['ten_control_pointer'])
    need(binding['ten_control_pointer'] == config['group_control_admission']['control_pointer'],
         'local_group_bound_control_pointer_disagrees')
    admitted = control._verify_control(data, source, spec['source_root_commit'], seal, ten,
        control_root_commit=config['group_control_admission']['control_root_commit'])
    return admitted, binding


def prepare_tickets(reservation, manifest, specifications, bindings, seal):
    need(len(manifest['workers']) == 10 and set(bindings) == set(specifications), 'local_group_exact_ten_conditions')
    common.specifications_valid(specifications, manifest, _recipe_validator=recipe_valid)
    directory = reservation.directory/'groups'/manifest['group_id']; extra = {}
    for i, worker in enumerate(manifest['workers']):
        case = worker['case_id']; path = directory/('scientific-binding-'+str(i)+'.json')
        write(path, bindings[case]); binding_valid(path, specifications[case], seal)
        extra[case] = {'scientific_binding': record(path)}
    return common._prepare_tickets(reservation, manifest, specifications, scope=SCOPE, schema_version=2,
        recipe_validator=recipe_valid, extra=extra)


def admit(path, *, main_condition, **args):
    from .main_evaluation_lineage import load as module
    source = Path(args['source_root']).resolve(strict=True)
    seal = module('local_group_admission_archive', source/control.SCRIPTS/'Seal-Server15Attempt.py')
    captured = {}
    def check(ticket, recipe):
        spec = dict(source_root=args['source_root'], source_root_commit=args['source_root_commit'],
            data_root=args['data_root'], protocol=args['protocol'], test_id=args['selected_test_id'],
            output=args['output'], memory_bytes=args['memory_bytes'], wall_seconds=args['wall_seconds'])
        binding_path = control.checked_record(ticket['scientific_binding'])
        directory = Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent == directory and len(load(directory/'manifest.json')['workers']) == 10,
             'local_group_binding_outside_ten_worker_group')
        captured['control'], captured['binding'] = binding_valid(binding_path, spec, seal,
            expected_condition=main_condition)
        captured['path'] = binding_path
    value = common._admit(path, **args, scope=SCOPE, schema_version=2, binding_validator=check)
    value.update(scientific_condition_admitted=True, scientific_execution_authorized=True,
        training_attested=False, classification_attested=False, control_admission=captured['control'])
    value['external_data_inputs'] += [{'name':'local_group_scientific_binding', **record(captured['path'])}]
    return value
