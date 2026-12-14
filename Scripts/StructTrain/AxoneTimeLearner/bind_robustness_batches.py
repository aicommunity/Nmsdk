"""Bind all P7 batches to sealed P6 outcomes; never train or invent parents.

Pure declaration generation does not establish evidence admission. The .15 CLI
resolves and rechecks every real parent before writing an authoring projection.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
from main_canonical_phase import all_ids
from robustness_batches import batches, encode
from robustness_execution_plan import make_plan

SPANS = (25, 50, 100, 200, 480)
BASE = h.BASE+'P7/'
OUTPUT = BASE+'window-batches-v1/'
FULL = 'all-310-parents-v1'
ENGINEERING = 'engineering-single-parent-v1'
SHARD_SIZE = 256
DATA = r'E:\Nmsdk-AxoneTimeLearner-Data'


def need(value, reason):
    if not value:
        raise ValueError('P7_binding_'+reason)


def expected_parents():
    result = {name: ('P4', int(name.split('_')[1][4:])) for name in all_ids()}
    for span in SPANS:
        for state in ('uniform', 'hetero'):
            for rule in ('managed', 'teacher_plastic', 'teacher_frozen', 'activity_plastic', 'activity_frozen'):
                result[f'span{span}_{state}_{rule}'] = ('P5', span)
    need(len(result) == 310, 'complete_model_universe')
    return result


def record(name, raw):
    return {'workspace_path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def source_inputs(source):
    result = {}
    for span in SPANS:
        names = [BASE+part+f'/span{span}_f20000.json' for part in
                 ('all-spans-robustness-source-v1', 'all-spans-robustness-execution-source-v1', 'window-batch-source-v1')]
        raw = [h.member(source, name).read_bytes() for name in names]
        need(all(b'\r' not in value for value in raw), 'source_must_be_exact_canonical_LF')
        corpus, plan, partition = [json.loads(value) for value in raw]
        refs = [record(name, value) for name, value in zip(names, raw)]
        need(corpus['span_ms'] == plan['span_ms'] == partition['span_ms'] == span and
             plan == make_plan(corpus, refs[0]), 'full_original_execution_plan')
        expected = batches(plan)
        expected['execution_plan_record'] = refs[1]
        need(partition == expected and len(partition['batches']) == 54, 'full_original_partition')
        result[span] = {'corpus': corpus, 'plan': plan, 'partition': partition,
                        'corpus_record': refs[0], 'plan_record': refs[1], 'batch_source_record': refs[2]}
    return result


def declaration_files(bindings, inputs, scope=FULL, accounted_reference=None):
    """Produce source configs, without claiming native/evidence admission."""
    need(scope in (FULL, ENGINEERING) and type(bindings) is list, 'explicit_scope')
    universe = expected_parents()
    names = [binding.get('model_id') for binding in bindings]
    need(all(type(name) is str and name in universe for name in names) and
         len(set(names)) == len(names), 'unknown_or_duplicate_model')
    need((scope == FULL and set(names) == set(universe)) or
         (scope == ENGINEERING and len(names) == 1), 'scope_requires_all_outcomes')
    need(set(inputs) == set(SPANS), 'all_five_source_durations')
    if accounted_reference is not None:
        from accounted_parent_catalog import reference_contract
        reference_contract(accounted_reference)
    files, tasks, parents = {}, [], []

    def put(name, value):
        raw = encode(value)
        need(name.startswith(OUTPUT) and name not in files and len(raw) <= 1024**2, 'file_scope_size_or_collision')
        files[name] = raw
        return record(name, raw)

    for binding in sorted(bindings, key=lambda value: value['model_id']):
        model = binding['model_id']
        family, span = universe[model]
        retained = type(binding.get('schema_version')) is int and binding['schema_version'] == 2 and binding.get('evidence_kind') == 'retained_main_composite'
        postcal = type(binding.get('schema_version')) is int and binding['schema_version'] == 3 and binding.get('evidence_kind') == 'retained_postcal_partial'
        need(binding.get('kind') == 'axone_robustness_frozen_parent_binding' and
             type(binding.get('schema_version')) is int and (binding['schema_version'] == 1 or retained or postcal) and
             binding.get('source_family') == family and type(binding.get('span_ms')) is int and
             binding['span_ms'] == span and type(binding.get('classifier_accepted_before_test')) is bool,
             'parent_identity_or_outcome')
        if retained:
            from retained_p7_parent import shape
            shape(binding)
            inner=binding['retained_parent_evidence']['completed_main_catalog']
            if inner.get('kind') == 'axone_accounted_frozen_parent_catalog_reference':
                need(accounted_reference == inner,'same_accounted_composite_reference')
        if postcal:
            from retained_postcal_p7_parent import shape
            shape(binding)
        parent_record = put(OUTPUT+'parents/'+model+'.json', binding)
        parents.append({'model_id': model, 'source_family': family, 'span_ms': span,
                        'classifier_accepted_before_test': binding['classifier_accepted_before_test'],
                        'record': parent_record})
        source = inputs[span]
        for batch in source['partition']['batches']:
            case = model+'__'+batch['id']
            need(re.fullmatch('[A-Za-z0-9_]{1,160}', case), 'native_identifier')
            condition = {'kind': 'axone_robustness_window_batch_configuration', 'schema_version': 1,
                         'runtime_execution_allowed': True, 'id': case, 'model_id': model,
                         'batch_id': batch['id'], 'data_root': DATA,
                         'parent_binding_record': parent_record,
                         **{key: source[key] for key in ('corpus_record', 'plan_record', 'batch_source_record')},
                         **{key: batch[key] for key in ('group_indices', 'samples', 'root_windows')}}
            if accounted_reference is not None:condition['accounted_parent_catalog'] = accounted_reference
            tasks.append({'id': case, 'record': put(OUTPUT+'conditions/'+case+'.json', condition)})
    shards = []
    for offset in range(0, len(tasks), SHARD_SIZE):
        shards.append(put(OUTPUT+f'shards/shard{offset//SHARD_SIZE:03d}.json', {
            'kind': 'axone_robustness_runtime_task_shard', 'schema_version': 1,
            'tasks': tasks[offset:offset+SHARD_SIZE]}))
    index = {'kind': 'axone_robustness_runtime_index', 'schema_version': 1,
             'runtime_execution_allowed': True, 'scope': scope, 'model_count': len(bindings),
             'task_count': len(tasks), 'shards': shards, 'scientific_matrix_complete': False,
             'native_resource_admission_complete': False}
    if accounted_reference is not None:index['accounted_parent_catalog'] = accounted_reference
    put(OUTPUT+'index.json', index)
    manifest = {
        'kind': 'axone_robustness_parent_binding_manifest', 'schema_version': 1, 'scope': scope,
        'model_count': len(bindings), 'task_count': len(tasks), 'shard_count': len(shards),
        'maximum_tasks_per_shard': SHARD_SIZE, 'parents': parents, 'index_record': record(OUTPUT+'index.json', files[OUTPUT+'index.json']),
        'full_parent_inventory_declared': scope == FULL, 'scientific_matrix_complete': False,
        'native_resource_admission_complete': False, 'training_performed': False, 'calibration_performed': False}
    if accounted_reference is not None:manifest['accounted_parent_catalog'] = accounted_reference
    put(OUTPUT+'manifest.json', manifest)
    need(len(tasks) == 54*len(bindings) and len(shards) == math.ceil(len(tasks)/SHARD_SIZE), 'all_batches_and_shards')
    return files


def member_record(data, pointer, path, artifact=None):
    """Join stored/raw bytes to a sealed manifest, not just a filesystem path."""
    need(not path.is_symlink() and not path.is_junction(), 'parent_file_alias')
    path = path.resolve(strict=True)
    folder = h.member(data, pointer['attempt_relative'])
    need(path.is_relative_to(folder) and path.is_file() and not path.is_symlink() and not path.is_junction(), 'parent_file_scope')
    raw = path.read_bytes()
    manifest = h.read(h.member(data, pointer['manifest_relative']))
    stored = {'bytes': len(raw), 'sha256': h.sha(raw)}
    need(manifest['files'][path.relative_to(folder).as_posix()] == stored, 'parent_file_manifest')
    if artifact is None:
        artifact = {'encoding': 'identity', 'stored_bytes': len(raw), 'stored_sha256': h.sha(raw),
                    'raw_bytes': len(raw), 'raw_sha256': h.sha(raw)}
    need(artifact['stored_bytes'] == len(raw) and artifact['stored_sha256'] == h.sha(raw), 'parent_artifact_stored_bytes')
    return {'data_relative_path': path.relative_to(data).as_posix(), **{key: artifact[key] for key in
            ('encoding', 'stored_bytes', 'stored_sha256', 'raw_bytes', 'raw_sha256')}}


def resolve_parent(data, request, inputs, seal, codec, reader):
    import all_span_local_evaluation as e
    name = request['model_id']
    need(name in expected_parents(), 'requested_unknown_model')
    family, span = expected_parents()[name]
    need(request.get('evidence_kind') in (None,'retained_main_composite','retained_postcal_partial'),'requested_evidence_kind')
    if request.get('evidence_kind') == 'retained_postcal_partial':
        import retained_postcal_p7_parent as postcal
        import retained_postcal_import as imported
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        state = request['retained_postcal_state']
        need(family == 'P4' and span == 200 and state['model_id'] == name, 'requested_postcal_case')
        imported.actual(postcal.POLICY)
        context = imported.read_parent(data,state,imported.read(postcal.POLICY['path']),canonical,full=True)
        result = postcal.binding(context)
        reader.parent(data,result,inputs[span]['corpus'],seal,codec)
        return result
    if request.get('evidence_kind') == 'retained_main_composite':
        import retained_p7_parent as retained
        import distributed_main_completion as completed
        adapter = retained.input_adapter();reference = request['completed_main_catalog']
        retained.catalog_handoff(data,reference,seal,adapter)
        proof = completed.pointer(data,reference['pointer'],seal,'analysis',full=False)
        catalog = completed.read(completed.member(data,proof['attempt_relative'])/'result.json')
        if reference.get('kind') == 'axone_accounted_frozen_parent_catalog_reference':
            import accounted_parent_catalog as accounted
            row=accounted.selected(catalog,name);selected=[row['retained_outcome']] if row['evidence_kind']=='retained_composite' else []
        else:
            completed.inventory(catalog);selected = [row for row in catalog['cases'] if row['case_id'] == name]
        need(family == 'P4' and len(selected) == 1 and selected[0]['evidence_kind'] == 'retained_composite','requested_composite_case')
        context = retained.read_parent(data,{key:selected[0]['references'][key]for key in retained.REFS},adapter,codec,full=True)
        result = retained.binding(context,reference)
        reader.parent(data,result,inputs[span]['corpus'],seal,codec)
        return result
    native_path = h.member(data, request['evaluation_native_pointer'])
    analysis_path = h.member(data, request['evaluation_analysis_pointer'])
    native = h.native_case(data, native_path, seal, 'evaluation', name) if family == 'P4' else e.evaluation_case(data, native_path, seal)
    need(native['case_id'] == name, 'requested_native_model')
    analysis_pointer = h.verified_pointer(data, analysis_path, seal, False)
    analysis_result_path = h.member(data, analysis_pointer['attempt_relative'])/'result.json'
    analysis = h.read(analysis_result_path)
    folder = native['gate']/'native-gate/native'/('AxoneMainEvaluation' if family == 'P4' else 'AxoneAllSpansLocalM4Evaluation')/name
    study = h.read(folder/'study.json')
    artifacts = {entry['path']: entry for entry in study['artifacts']}
    need(len(artifacts) == len(study['artifacts']), 'repeated_parent_artifact')

    def document(base):
        selected = [entry for key, entry in artifacts.items() if key in (base, base+'.zlib')]
        need(len(selected) == 1, 'parent_document:'+base)
        entry = selected[0]
        return member_record(data, native['pointer'], folder/entry['path'], entry)

    def pointer(path, value):
        raw = path.read_bytes()
        return {'archive_relative': path.relative_to(data).as_posix(), 'bytes': len(raw),
                'sha256': h.sha(raw), 'manifest_sha256': value['manifest']['sha256']}

    binding = {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
               'model_id': name, 'source_family': family, 'span_ms': span,
               'classifier_accepted_before_test': analysis['classifier_accepted_before_test'],
               'evaluation_native_pointer': pointer(native_path, native['pointer']),
               'evaluation_analysis_pointer': pointer(analysis_path, analysis_pointer),
               'evaluation_analysis_result': member_record(data, analysis_pointer, analysis_result_path),
               'evaluation_native_study': member_record(data, native['pointer'], folder/'study.json'),
               'evaluation_archive': document('evaluation-archive.json'),
               'pre_test_lock': document('pre-test-lock.json'), 'evaluation_corpus': document('corpus.json')}
    reader.parent(data, binding, inputs[span]['corpus'], seal, codec)
    return binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'data-root', 'request', 'archive-adapter', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--archive-adapter-sha256', required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    need(h.sha(args.archive_adapter.read_bytes()) == args.archive_adapter_sha256, 'archive_adapter_bytes')
    seal = h.load('P7_binding_archive', args.archive_adapter)
    data, _, _ = seal.root_identity(args.data_root, h.ARCHIVE)
    need(str(data) == DATA, 'authoritative_data_root')
    source = args.source_root.resolve(strict=True)
    need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
         h.member(source, h.SCRIPTS+'bind_robustness_batches.py').read_bytes() == Path(__file__).read_bytes() and
         not args.output.exists(), 'published_source_and_fresh_authoring_projection')
    output = args.output.resolve()
    need(output.is_relative_to(Path(r'C:\Projects')) and not output.is_relative_to(source) and
         not source.is_relative_to(output), 'source_and_projection_separated')
    request_raw = args.request.read_bytes()
    request = json.loads(request_raw)
    need(request.get('kind') == 'axone_robustness_parent_binding_request' and
         type(request.get('schema_version')) is int and request['schema_version'] == 1 and
         request.get('scope') in (FULL, ENGINEERING) and type(request.get('parents')) is list, 'request_schema')
    inputs = source_inputs(source)
    reader = h.load('P7_binding_reader', source/(h.SCRIPTS+'Analyze-Server15RobustnessBatch.py'))
    codec = h.load('P7_binding_codec', source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    bindings = [resolve_parent(data, value, inputs, seal, codec, reader) for value in request['parents']]
    reference=request.get('accounted_parent_catalog')
    if reference is not None:
        import accounted_parent_catalog as accounted
        from retained_p7_parent import input_adapter
        accounted.handoff(data,reference,seal,input_adapter())
    files = declaration_files(bindings, inputs, request['scope'],reference)
    # Re-read full sealed evidence and source before materializing any config.
    need(inputs == source_inputs(source) and args.request.read_bytes() == request_raw, 'source_or_request_changed')
    for value, binding in zip(request['parents'], bindings):
        need(resolve_parent(data, value, inputs, seal, codec, reader) == binding, 'parent_changed_during_binding')
    output.mkdir()
    for name, raw in files.items():
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        need(path.read_bytes() == raw, 'projection_readback')
    print(json.dumps({'scope': request['scope'], 'parents': len(bindings), 'files': len(files),
                      'models_executed': False, 'native_resource_admission_complete': False}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
