"""Retain the accepted axonal short-receiver physics in the new study archive.

Original class images and every source byte stay unchanged. These are source
model specifications, never trained states or admission at a different rate.
"""
from pathlib import Path, PurePosixPath

from .external_archive import store, materialize, resolve
from .generated_metadata import write_json_record
from .native_evidence import load, require
from .runtime import file_record

MANIFEST_SHA256 = '63fbe6ec9c183d84e69df2a41b3f536cfaeb2abbebef7a0db37e4e5dfc02e31d'
SOURCE_ARCHIVE_ID = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
CASES = ('independent_c1000pf', 'independent_c25pf', 'branch_c1000pf', 'branch_c25pf')


def retain(source_root, output, context):
    primary = context.checked(); source_root = Path(source_root).resolve(strict=True)
    output = Path(output).parent.resolve(strict=True)/Path(output).name
    require(output.parent == primary/'historical-input-cache' and not output.exists(),
            'dendr_receiver_new_scoped_cache')
    manifest_path = source_root/'Seals/aux-receiver-kernel-02/manifest.json'
    manifest_binding = file_record(manifest_path)
    require(manifest_binding['size'] == 7825 and manifest_binding['sha256'] == MANIFEST_SHA256,
            'dendr_receiver_pinned_source_manifest')
    manifest = load(manifest_path); marker_path = source_root/'archive.root.json'
    marker = file_record(marker_path)
    require((marker['size'], marker['sha256']) == (manifest['marker']['bytes'], manifest['marker']['sha256']) and
            load(marker_path)['archive_id'] == manifest['archive_id'] == SOURCE_ARCHIVE_ID and
            manifest['kind'] == 'axone_server15_attempt_manifest' and manifest['schema_version'] == 1 and
            manifest['file_count'] == len(manifest['files']) == 41 and
            manifest['total_bytes'] == sum(r['bytes'] for r in manifest['files'].values()) and
            manifest['status']['complete'] is True and manifest['status']['native_checks_passed'] is True and
            manifest['status']['process_closure'] == 'bound_windows_job_closed',
            'dendr_receiver_accepted_source_scope')
    source = source_root/manifest['attempt_relative']; selected = {}
    for name, reference in manifest['files'].items():
        path = PurePosixPath(name)
        require(not path.is_absolute() and '..' not in path.parts and str(path) == name,
                'dendr_receiver_source_path')
        actual = file_record(source/name)
        require((actual['size'], actual['sha256']) == (reference['bytes'], reference['sha256']),
                'dendr_receiver_source_changed:'+name)
        if name.startswith('native-gate/native/AxoneReceiverKernel/'):
            require(len(path.parts) == 5 and path.parts[-2] in CASES and path.name in
                    ('kernel.json', 'receiver-archive.json', 'single-pulse.csv'), 'dendr_receiver_unknown_source_member')
            selected[name] = actual
    require(len(selected) == 12, 'dendr_receiver_complete_source_members')
    output.mkdir(); records = {}
    for name, binding in selected.items():
        short = PurePosixPath(name); case = short.parts[-2]
        reference = store(source/name, context)
        require((reference['bytes'], reference['sha256']) == (binding['size'], binding['sha256']),
                'dendr_receiver_archive_copy_changed')
        destination = output/case/short.name; destination.parent.mkdir(exist_ok=True)
        materialize(reference, destination, context)
        records.setdefault(case, {})[short.name] = dict(path=case+'/'+short.name, reference=reference)
    manifest_ref = store(manifest_path, context); marker_ref = store(marker_path, context)
    index = dict(kind='dendr_timelearner2_receiver_source_index', schema_version=1,
        source_archive_id=SOURCE_ARCHIVE_ID, source_manifest=manifest_ref, source_marker=marker_ref,
        source_attempt=manifest['attempt_relative'], all_source_files_verified=41,
        source_files_deleted=0, source_frequency_hz=20000, cases=records,
        native_admission_at_new_frequency=False, scientific_trains=0, scientific_verdict=None)
    write_json_record(output/'index.json', index, output_root=output)
    for case in CASES: receiver(output, case, context)
    require(file_record(manifest_path) == manifest_binding, 'dendr_receiver_source_manifest_changed')
    return index


def receiver(directory, case, context):
    directory = Path(directory).resolve(strict=True); index = load(directory/'index.json')
    require(index['kind'] == 'dendr_timelearner2_receiver_source_index' and index['schema_version'] == 1 and
            set(index['cases']) == set(CASES) and case in CASES and
            index['source_manifest']['sha256'] == MANIFEST_SHA256, 'dendr_receiver_index')
    result = {}
    for name, record in index['cases'][case].items():
        require(record['path'] == case+'/'+name and name in ('kernel.json', 'receiver-archive.json', 'single-pulse.csv'),
                'dendr_receiver_member_path')
        original = resolve(record['reference'], context)
        path = directory/record['path']; binding = file_record(path)
        require((binding['size'], binding['sha256']) == (record['reference']['bytes'], record['reference']['sha256']),
                'dendr_receiver_retained_member_changed')
        result[name] = load(original) if name.endswith('.json') else binding
    kernel, archive = result['kernel.json'], result['receiver-archive.json']
    capacity = 1e-9 if case.endswith('c1000pf') else 25e-12
    require(kernel['id'] == case and kernel['complete'] is True and kernel['frequency_hz'] == 20000 and
            kernel['receiver_capacity_f'] == capacity and kernel['short_attachment'] == 1 and
            kernel['initial_threshold'] == 1 and kernel['training_performed'] is False and
            kernel['axon_present'] is False and kernel['classification_evaluated'] is False and
            archive['metadata']['state_kind'] == 'model_spec' and archive['metadata']['training']['status'] == 'not_trained' and
            kernel['receiver_archive_sha256'] == index['cases'][case]['receiver-archive.json']['reference']['sha256'] and
            kernel['csv_sha256'] == result['single-pulse.csv']['sha256'], 'dendr_receiver_source_contract')
    for membrane in kernel['membrane_readback']:
        require(membrane['exc_capacity_f'] == membrane['inh_capacity_f'] == capacity and
                membrane['exc_resistance_ohm'] == membrane['exc_resting_resistance_ohm'] == 1e7 and
                membrane['inh_resistance_ohm'] == membrane['inh_resting_resistance_ohm'] == 1e8 and
                membrane['feedback_gain'] == 2 and membrane['average_potential'] is True,
                'dendr_receiver_source_physics')
    return kernel, archive
