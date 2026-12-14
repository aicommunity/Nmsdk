"""Distinct engineering slots, reusing the original Windows group kernel checks."""
from pathlib import Path
import shared_m4_runtime_contract as h
from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load, private, record, write

SCOPE = 'shared_m4_engineering_private_slots_v1'


def gate_entry(): return Path(__file__).with_name('Run-Server15NativeGate.py').resolve(strict=True)


def native_arguments(item, ordinal):
    cache = Path(r'C:\Projects\nmsdk-axone-builds') / h.BUILD_NAME / 'CMakeCache.txt'
    return ['--source-root', str(item['source_root']), '--runtime', str(item['runtime']), '--cache', str(cache),
        '--protocol', str(item['protocol']), '--data-root', str(item['data_root']), '--output', str(item['output']),
        '--archive-id', item['archive_id'], '--expected-root-commit', h.COMPILED_ROOT, '--partition', 'all',
        '--case-id', item['test_id'], '--wall-seconds', '86400', '--memory-bytes', str(h.NATIVE_MEMORY),
        '--native-group-ticket', '../native-' + str(ordinal) + '.json']


def recipe_valid(recipe, selected):
    h.need(recipe['kind'] == h.KIND and recipe['protocol_id'] == 'P8-shared-m4-runtime-v3' and
        recipe['group_resource_profile'] == h.PROFILE and recipe['maximum_simultaneous_conditions'] == 10 and
        recipe['group_slot_required'] is True and recipe['group_execution_allowed'] is True and
        recipe['runtime_execution_allowed'] is True and recipe['verified_control'] is not None and
        selected in recipe['expected_test_ids'], 'group_recipe')


def specifications_valid(specifications, manifest):
    workers = manifest['workers']
    h.need(1 <= len(workers) <= 10 and set(specifications) == {w['case_id'] for w in workers}, 'group_slot_inventory')
    roots, runtimes, outputs = set(), [], []
    for ordinal, worker in enumerate(workers):
        identity = worker['case_id']; h.need(identity in h.ids(), 'group_original_condition')
        item = specifications[identity]
        h.need(set(item) == {'source_root', 'source_root_commit', 'data_root', 'archive_id', 'runtime', 'protocol',
            'test_id', 'output', 'memory_bytes', 'wall_seconds'}, 'group_slot_fields')
        source = private(item['source_root']).resolve(strict=True); data = private(item['data_root']).resolve(strict=True)
        runtime = private(item['runtime']).resolve(strict=True); output = private(item['output'])
        recipe = load(private(item['protocol']).resolve(strict=True)); recipe_valid(recipe, item['test_id'])
        h.need(item['source_root_commit'] == h.COMPILED_ROOT and item['test_id'] == h.native_id(identity) and
            item['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154', 'group_compiled_condition_scope')
        h.need(runtime == h.slot_runtime(data, identity).resolve() and output == data / 'NativeChecks' /
            h.claim_value(recipe, identity)['attempt_id'], 'group_exact_private_paths')
        h.need(worker['memory_bytes'] == h.OUTER_MEMORY and worker['maximum_processes'] == 32 and
            worker['maximum_wall_seconds'] == 87000 and item['memory_bytes'] == h.NATIVE_MEMORY and
            item['wall_seconds'] == 86400, 'group_explicit_resource_profile')
        h.need(worker['entry'] == record(gate_entry()) and worker['arguments'] == native_arguments(item, ordinal),
            'group_exact_worker_entry_and_arguments')
        h.need(not any(runtime == p or runtime.is_relative_to(p) or p.is_relative_to(runtime) for p in runtimes) and
            not any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in outputs), 'group_overlapping_slots')
        runtimes.append(runtime); outputs.append(output); roots.add((str(source), str(data), item['source_root_commit'], item['protocol']))
    h.need(len(roots) == 1, 'group_mixed_roots_or_protocols')


def binding_valid(binding_path, spec):
    binding_path = private(binding_path).resolve(strict=True); binding = h.read(binding_path)
    h.need(set(binding) == {'kind', 'schema_version', 'condition_id', 'condition_record', 'primary_claim', 'capacity_declaration'} and
        binding['kind'] == 'axone_shared_m4_engineering_slot_binding' and binding['schema_version'] == 1, 'group_binding_schema')
    identity = binding['condition_id']; h.need(h.native_id(identity) == spec['test_id'], 'group_binding_identity')
    recipe = h.read(spec['protocol']); recipe_valid(recipe, spec['test_id'])
    h.need(binding['condition_record'] == recipe['condition_records'][identity], 'group_condition_record')
    claim = h.claim_path(identity)
    h.need(binding['primary_claim'] == h.record(claim) and h.read(claim) == h.claim_value(recipe, identity) and
        binding['capacity_declaration'] == h.record(claim.with_name('capacity.json')), 'group_primary_or_capacity_changed')
    return dict(condition_id=identity, primary_claim=binding['primary_claim'], quantity=h.capacity_claim(identity),
                full_P8_accepted=False, classification_attested=False)


def prepare_tickets(reservation, manifest, specifications, bindings):
    # Unlike old P5, this explicit scope permits its byte-bound external recipe.
    # The frozen compiled SDK is never edited to add metadata.
    specifications_valid(specifications, manifest)
    capability = reservation.capability
    h.need(capability['maximum_workers'] == 10 and capability['memory_capacity_bytes'] == 13 * 1024**3 and
        capability['coordinator_memory_bytes'] == 512 * 1024**2 and
        capability['minimum_free_memory_bytes'] >= 4 * 1024**3, 'group_explicit_aggregate_memory_profile')
    h.need(set(bindings) == set(specifications), 'group_binding_inventory')
    directory = reservation.directory / 'groups' / manifest['group_id']; paths = {}
    for ordinal, worker in enumerate(manifest['workers']):
        identity = worker['case_id']; spec = specifications[identity]
        binding_path = directory / ('engineering-binding-' + str(ordinal) + '.json')
        write(binding_path, bindings[identity]); binding_valid(binding_path, spec)
        runtime_inventory = directory / ('runtime-' + str(ordinal) + '.json')
        write(runtime_inventory, common.inventory(spec['runtime']))
        path = directory / ('native-' + str(ordinal) + '.json')
        ticket = dict(kind=common.KIND, schema_version=2, execution_scope=SCOPE, group_id=manifest['group_id'],
            registry_directory=str(reservation.directory), case_id=identity,
            source_root=str(Path(spec['source_root']).resolve()), source_root_commit=spec['source_root_commit'],
            data_root=str(Path(spec['data_root']).resolve()), archive_id=spec['archive_id'],
            runtime_directory=str(Path(spec['runtime']).resolve()), runtime_inventory=record(runtime_inventory),
            protocol=record(Path(spec['protocol']).resolve()), selected_test_id=spec['test_id'],
            output_directory=str(Path(spec['output']).resolve()), memory_bytes=spec['memory_bytes'], wall_seconds=spec['wall_seconds'],
            slot_lock=str(directory / ('native-' + str(ordinal) + '.lock')), scientific_binding=record(binding_path))
        write(path, ticket); reservation.attach_before_start(manifest['group_id'], identity, path)
        attach_primary(identity, path, directory / 'manifest.json'); paths[identity] = path
    return paths


def attach_primary(identity, ticket, manifest):
    write(h.claim_path(identity).with_name('group.json'), dict(ticket=h.record(ticket), manifest=h.record(manifest)))


def check_primary_association(identity, ticket, manifest):
    value = h.read(h.claim_path(identity).with_name('group.json'))
    h.need(value == dict(ticket=h.record(ticket), manifest=h.record(manifest)), 'group_primary_association_changed')


def admit(path, **args):
    captured = {}
    def check(ticket, recipe):
        recipe_valid(recipe, args['selected_test_id'])
        binding_path = Path(ticket['scientific_binding']['path'])
        directory = Path(ticket['registry_directory']) / 'groups' / ticket['group_id']
        h.need(binding_path.parent == directory and h.record(binding_path) == ticket['scientific_binding'], 'group_binding_location_or_bytes')
        check_primary_association(ticket['case_id'], Path(path), directory / 'manifest.json')
        spec = dict(source_root=args['source_root'], source_root_commit=args['source_root_commit'], data_root=args['data_root'],
            archive_id=args['archive_id'], runtime=args['runtime'], protocol=args['protocol'], test_id=args['selected_test_id'],
            output=args['output'], memory_bytes=args['memory_bytes'], wall_seconds=args['wall_seconds'])
        captured['value'] = binding_valid(binding_path, spec); captured['path'] = binding_path
    value = common._admit(path, **args, scope=SCOPE, schema_version=2, binding_validator=check)
    h.need(value['caller_pid'] == value['worker_binding']['pid'], 'group_gate_must_be_original_outer_worker')
    value.update(engineering_m4_slot_verified=True, classification_attested=False, full_P8_accepted=False,
                 physical_binding=captured['value'])
    value['external_data_inputs'].append(dict(name='shared_m4_engineering_binding', **record(captured['path'])))
    return value
