"""Explicit closed310 compute boundary; partial P6 stays partial."""
import copy
from pathlib import Path

import accounted_parent_catalog as catalogue
import bound_p7_authoring as authoring
from accounted_parent_publication import file_record

MODE = 'accounted_310_parent_catalogue_read_back'
PRED = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/engineering-pipeline-source-v1/compute-predecessor.json'


def need(value, reason):
    if not value:
        raise ValueError('accounted_P7_compute_'+reason)


def contract(value):
    import robustness_compute_guard as compute
    need(type(value.get('schema_version')) is int and value['schema_version'] == 5 and
         'completed_main_evaluation' not in value and 'completed_distributed_main_evaluation' not in value,
         'explicit_unambiguous_schema5')
    previous = copy.deepcopy(value)
    previous['schema_version'] = 2
    reference = previous.pop('accounted_parent_catalog')
    physical = previous.pop('accounted_publication_record')
    compute.contract(previous)
    catalogue.reference_contract(reference)
    paths = authoring.publication_paths(physical)
    if paths['successor']:
        need(reference['reader_producer_root'] == authoring.CLOSED432_PRODUCER,
             'closed432_catalogue_producer')
    file_record({key: physical[key] for key in ('bytes', 'sha256')})


def declaration(previous, reference, publication_record):
    import robustness_compute_guard as compute
    compute.contract(previous)
    value = copy.deepcopy(previous)
    value.pop('completed_main_evaluation', None)
    value.pop('completed_distributed_main_evaluation', None)
    value.update(schema_version=5, accounted_parent_catalog=copy.deepcopy(reference),
                 accounted_publication_record=copy.deepcopy(publication_record))
    contract(value)
    return value


def readback(data, specification, seal):
    """Admitted final publication + full catalogue/closed-control handoff."""
    contract(specification)
    reference = specification['accounted_parent_catalog']
    documents = authoring.publication_documents(specification['accounted_publication_record'])
    need(documents['reference'] == reference, 'same_published_catalogue')
    from retained_p7_parent import input_adapter
    handoff = catalogue.handoff(data, reference, seal, input_adapter())
    need(handoff.get('global_parent_catalog_admitted') is True and
         handoff.get('parent_count') == 310 and handoff.get('complete_numeric_parent_count') == 300 and
         handoff.get('partial_numeric_parent_count') == 10 and handoff.get('p6_full_numeric_completion') is False and
         handoff.get('selected_parent_still_requires_full_archive_verification') is True, 'accounted_not_full_numeric')
    proof = catalogue.archive_pointer(data, reference['pointer'], seal, 'analysis', full=False)
    records = [*documents['records'], *handoff['control_records'].values(), *handoff['finalizer_records']]
    for path in (catalogue.legacy.member(data, proof['manifest_relative']),
                 catalogue.legacy.member(data, proof['attempt_relative'])/'result.json'):
        records.append(dict(path=str(path), **authoring.record(path)))
    unique = {}
    for row in records:
        need(type(row) is dict and {'path', 'bytes', 'sha256'} <= set(row), 'physical_boundary_record')
        canonical = {key: row[key] for key in ('path', 'bytes', 'sha256')}
        if row['path'] in unique: need(unique[row['path']] == canonical, 'conflicting_boundary_record')
        unique[row['path']] = canonical
    return dict(handoff, accounted_catalogue_reference=copy.deepcopy(reference),
                boundary_records=[unique[name] for name in sorted(unique)],
                metadata_handoff_is_not_a_future_launch_lease=True)


def changed(observation):
    value = observation['P4_terminal_readback']
    need(value.get('parent_count') == 310 and value.get('complete_numeric_parent_count') == 300 and
         value.get('partial_numeric_parent_count') == 10 and value.get('p6_full_numeric_completion') is False,
         'unchanged_accounting_semantics')
    records = value['boundary_records']
    need(type(records) is list and records, 'nonempty_closed_boundary')
    for row in records:
        path = Path(row['path'])
        if not path.is_file() or authoring.record(path) != {key: row[key] for key in ('bytes', 'sha256')}:
            return 'accounted_P6_boundary_record_changed'
    return None


def rebind_metadata(original, scientific_load, specification):
    """Update technical recipes/groups only; every scientific config stays exact.

    Pure source construction. A caller must first admit the real closed
    catalogue and authoring publications, then publish the changed code.
    """
    contract(specification)
    import bind_robustness_batches as bindings
    import robustness_native_contract as native
    import robustness_runtime_projection as runtime
    import robustness_group_plan as groups
    import robustness_window_control as control
    need(type(original) is dict and len(original) == 35601 and PRED not in original, 'full_original_projection')
    index, shards, unused = native.selectors(original.__getitem__)
    need(index['scope'] == bindings.FULL and index['model_count'] == 310 and index['task_count'] == 16740 and
         index['accounted_parent_catalog'] == specification['accounted_parent_catalog'], 'same_full310_reference')
    extra = {PRED: bindings.encode(specification)}
    files = dict(original)
    def load(name):
        if name in extra: return extra[name]
        return files[name] if name in files else scientific_load(name)
    shared = [native.canonical_record(name, load(name)) for name in native.OWN]
    selection = native.selectors(load)
    allowed = set()
    for number in range(len(shards)):
        name = runtime.PROTOCOLS+f'shard{number:03d}.json'
        files[name] = bindings.encode(native.recipe(load, shared, number, selection))
        allowed.add(name)
    for generated in (groups.declaration_files(load, selection), control.declaration_files(load, selection)):
        files.update(generated); allowed.update(generated)
    need(len(allowed) == 1743 and set(files) == set(original), 'only_existing_technical_members')
    for name in set(original)-allowed:
        need(files[name] == original[name], 'scientific_configuration_changed')
    changed = sorted(name for name in allowed if files[name] != original[name])
    return files, extra, dict(kind='axone_accounted_compute_boundary_source_derivative', schema_version=1,
        original_files=35601, technical_members=1743, changed_technical_files=len(changed),
        unchanged_scientific_files=33858, scientific_conditions_unchanged=16740,
        parent_bindings_unchanged=310, partial_numeric_parents=10, p6_full_numeric_completion=False,
        source_predecessor_record=bindings.record(PRED, extra[PRED]),
        model_executed=False, compiler_executed=False, scientific_P7_admitted=False)
