"""Admit explicitly closed config bytes and the686 library execution closure.

No compiler or model. The first actual build still needs a published Bin,
immutable execution SDK and its separate qualified operational controller.
"""
import copy
import hashlib
import json
from pathlib import PureWindowsPath
import re

import p7_common_corpus as common

BASE_ROOT = '686dbaf1267f2844f9eab939038617f0e9f7ae5c'
LIBRARIES = {
    'Libraries/Nmsdk-MotionControlLib': '85e4494e8596b0998feebff7da2f8d421a6df66f',
    'Libraries/Nmsdk-PulseLib': 'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4',
    'Libraries/Rdk-BasicLib': '2927cad5a7456b301217b7abb228f12c9a359ea9',
    'Libraries/Rdk-CvBasicLib': 'c471297811367abd348c6258bdaeaf8e1a40c7bd',
    'Libraries/Rdk-HardwareLib': 'de40b008e990105856726e01230dde19f42a90a9',
    'Rdk': 'd59225a760d62de3ebb5843a0355e8130d6d0dc0',
}
C = PureWindowsPath('C:/Projects/nmsdk-axone-control')
D = PureWindowsPath('E:/Nmsdk-AxoneTimeLearner-Data')
PUBLICATION = D/'Reviews/closed-p7-derivative410-01/publication.json'
OWNER = C/'closed-p7-derivative410-owner-01/result.json'
PROOF = PUBLICATION.parent/'verification.json'
INVENTORY = PUBLICATION.parent/'derivative-files.json'
PROJECTION = PureWindowsPath('C:/Projects/axp7-compute410-01')
PRODUCER_ROOT = '2a4bc136b59f5071e715b5843b2f2c1f7d0fd221'
PRODUCER_BIN = '8efb74582329abeb3e773bd6ef662f976a732aab'
WORKER_FT = '134412506521946539'
CLOSED436 = D/'Reviews/closed-p7-derivative436-01/publication.json'
CLOSED436_ROUTE = 'closed436-source01'
P7 = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
INDEX = P7+'window-batches-v1/index.json'
CONTROL = P7+'window-control-v1/plan.json'
PRED = P7+'engineering-pipeline-source-v1/compute-predecessor.json'
MIB = 1024**2


def need(value, reason):
    if not value:
        raise ValueError('full_bound_P7_build_'+reason)


def commit(value):
    need(type(value) is str and re.fullmatch('[0-9a-f]{40}', value), 'git_commit')
    return value


def execution_identity(own, execution, compiled):
    """Explicit execution source differs from the physical compiled library SDK."""
    root, data = commit(own['root_commit']), commit(own['bin_commit'])
    keys = {'root', 'Bin', *LIBRARIES}
    need(root != BASE_ROOT and set(execution) == set(compiled) == keys, 'exact_source_closures')
    for closure in (execution, compiled):
        need(all(type(row) is dict and row.get('status') == '' and
                 commit(row['head']) == row['head'] and
                 (name == 'root' or row.get('recorded_gitlink') == row['head'])
                 for name, row in closure.items()), 'clean_recorded_gitlinks')
    need(execution['root']['head'] == root and execution['Bin']['head'] == data and
         compiled['root']['head'] == BASE_ROOT and
         compiled['Bin']['head'] == 'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9', 'explicit_execution_and_base_roots')
    need(all(execution[name]['head'] == compiled[name]['head'] == expected
             for name, expected in LIBRARIES.items()), 'all_six_compiled_library_links')
    return dict(kind='axone_full_P7_execution_source_identity', schema_version=1,
        execution_root=root, bin_commit=data, compiled_base_root=BASE_ROOT,
        compiled_library_links=copy.deepcopy(LIBRARIES), execution_source_closure=copy.deepcopy(execution),
        full_current_sdk_rebuilt=False, scientific_P7_admitted=False)


def reference(value, path, maximum=MIB):
    from closed_p7_projection import reference as fixed_reference
    return fixed_reference(value, path, maximum)


def _legacy_closed_derivative(publication_record, bound, admit_original):
    """Fixed naturally closed410 plus its genuinely closed original407."""
    from closed_p7_projection import natural, PUBLICATION as ORIGINAL
    marker_ref = reference(publication_record, PUBLICATION)
    marker = bound(marker_ref)
    need(marker.get('kind') == 'axone_closed_full_P7_compute_derivative_publication' and
         marker.get('complete') is True and all(marker.get(key) is False for key in
         ('models_executed', 'compiler_executed', 'scientific_P7_admitted')), 'closed_non_model410_marker')
    owner_ref = reference(marker['owner'], OWNER); proof_ref = reference(marker['verification'], PROOF)
    owner = bound(owner_ref)
    need(owner.get('complete') is True and owner.get('finished') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         owner.get('verification') == proof_ref and natural(owner['owned_job']) and
         owner['owned_job']['process_times']['creation_filetime'] == WORKER_FT, 'natural_original410_owner')
    proof = bound(proof_ref)
    need(proof.get('complete') is True and proof.get('finished') is True and
         all(proof.get(key) is True for key in ('original407_projection_unchanged',
         'full35601_original_files_read_back', 'compiled_sdk_unchanged', 'source_only_derivative',
         'publication_to_Git_still_required')) and
         all(proof.get(key) is False for key in ('compiler_executed', 'models_executed',
         'scientific_P7_admitted', 'original407_repeated', 'p6_full_numeric_completion',
         'actual_full_bound_build_executed')), 'actual_metadata_only410')
    need(proof['producer_root'] == PRODUCER_ROOT and proof['bin_commit'] == PRODUCER_BIN and
         all(type(proof.get(key)) is int and proof[key] == expected for key, expected in
         dict(scientific_files_unchanged=33858, scientific_conditions_unchanged=16740,
              parent_bindings_unchanged=310, partial_numeric_parents=10, control_aliases=11).items()),
         'same_full410_scope_and_producer')
    output = proof['output']
    need(PureWindowsPath(output['projection_directory']) == PROJECTION and
         type(output['configuration_files']) is int and output['configuration_files'] == 35602,
         'actual410_projection_directory')
    inventory = reference(output['inventory'], INVENTORY, 32*MIB)
    original_ref = reference(proof['original407_publication'], ORIGINAL)
    original = admit_original(original_ref)
    return dict(publication=marker_ref, owner=owner_ref, proof=proof_ref, inventory=inventory,
        original407_publication=original_ref, original375_publication=original['original375_publication'],
        predecessor_record=copy.deepcopy(output['predecessor_record']), projection_directory=str(PROJECTION),
        records=[marker_ref, owner_ref, proof_ref, inventory, *original['records']], scientific_P7_admitted=False)


def closed_derivative(publication_record, bound, admit_original):
    """The successor uses its actual436 worker; original410 remains separate."""
    need(type(publication_record) is dict and type(publication_record.get('path')) is str,
         'source_derivative_record')
    if PureWindowsPath(publication_record['path']) != CLOSED436:
        return _legacy_closed_derivative(publication_record, bound, admit_original)
    import closed_p7_projection as source
    import bound_p7_authoring as authoring
    marker_ref = reference(publication_record, CLOSED436)
    marker = bound(marker_ref)
    need(set(marker) == {'kind', 'complete', 'owner', 'verification', 'models_executed',
         'compiler_executed', 'scientific_P7_admitted'} and
         marker['kind'] == 'axone_closed_full_P7_compute_derivative_publication' and marker['complete'] is True and
         all(marker[key] is False for key in ('models_executed', 'compiler_executed', 'scientific_P7_admitted')),
         'closed436_non_model_marker')
    owner_ref = reference(marker['owner'], C/'closed-p7-derivative436-owner-01/result.json')
    proof_ref = reference(marker['verification'], CLOSED436.parent/'verification.json')
    owner = bound(owner_ref)
    need(owner.get('complete') is True and owner.get('finished') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         owner.get('verification') == proof_ref and source.natural(owner['owned_job']) and
         owner['owned_job']['process_times']['creation_filetime'] == '134412926792698956' and
         owner['owned_job'].get('job_name') == 'Local\\AxoneWorker-c66d90bd-1d75-46ee-9adf-a80182314630',
         'actual436_naturally_closed_worker')
    proof = bound(proof_ref)
    need(proof.get('complete') is True and proof.get('finished') is True and
         all(proof.get(key) is True for key in ('source_authoring_projection_unchanged',
         'full35601_source_files_read_back', 'compiled_sdk_unchanged', 'source_only_derivative',
         'publication_to_Git_still_required')) and
         all(proof.get(key) is False for key in ('compiler_executed', 'models_executed', 'training_performed',
         'scientific_P7_admitted', 'original407_repeated', 'original410_repeated', 'source_author434_repeated',
         'old_source_suites_repeated', 'p6_full_numeric_completion', 'actual_full_bound_build_executed')),
         'actual436_metadata_only_scope')
    need(proof['producer_root'] == '9cb0fc315649d295749527b02a0fea37eae947c7' and
         proof['bin_commit'] == '76e97be1107299cfbdca18c110b51635c4066bb1' and
         proof.get('source_authoring_route') == source.CLOSED434_ROUTE and
         proof.get('catalogue_publication') == authoring.CLOSED432_RECORD and
         all(type(proof.get(key)) is int and proof[key] == expected for key, expected in
         dict(scientific_files_unchanged=33858, scientific_conditions_unchanged=16740,
              parent_bindings_unchanged=310, partial_numeric_parents=10, control_aliases=11).items()),
         'same_full436_scope_and_producer')
    output = proof['output']
    directory = PureWindowsPath('C:/Projects/axp7-compute436-01')
    need(PureWindowsPath(output['projection_directory']) == directory and
         type(output['configuration_files']) is int and output['configuration_files'] == 35602,
         'actual436_projection_directory')
    inventory = reference(output['inventory'], CLOSED436.parent/'derivative-files.json', 32*MIB)
    original_ref = reference(proof['source_authoring_publication'], source.CLOSED434)
    original = admit_original(original_ref)
    need(original.get('publication') == original_ref and
         original.get('source_authoring_route') == source.CLOSED434_ROUTE and
         source.catalogue_publication(original) == authoring.CLOSED432_RECORD,
         'actual434_and432_not_historical_positive_aliases')
    return dict(publication=marker_ref, owner=owner_ref, proof=proof_ref, inventory=inventory,
        derivative_route=CLOSED436_ROUTE, source_authoring_publication=original_ref,
        source_authoring_route=source.CLOSED434_ROUTE, catalogue_publication=copy.deepcopy(authoring.CLOSED432_RECORD),
        predecessor_record=copy.deepcopy(output['predecessor_record']), projection_directory=str(directory),
        records=[marker_ref, owner_ref, proof_ref, inventory, *original['records']], scientific_P7_admitted=False)


def data_origin(gate, inventory):
    """Match schema2 canonical roles without granting old failed producers success."""
    if 'derivative_route' in gate:
        import closed_p7_projection as source
        import bound_p7_authoring as authoring
        need(gate['derivative_route'] == CLOSED436_ROUTE and
             type(inventory.get('schema_version')) is int and inventory['schema_version'] == 2 and
             all(key not in gate and key not in inventory for key in
                 ('original407_publication', 'original375_publication')) and
             reference(gate['publication'], CLOSED436) == gate['publication'] and
             inventory.get('source_authoring_publication') == gate['source_authoring_publication'] and
             inventory.get('source_authoring_route') == gate['source_authoring_route'] == source.CLOSED434_ROUTE and
             inventory.get('catalogue_publication') == gate['catalogue_publication'] == authoring.CLOSED432_RECORD,
             'explicit_schema2_successor_origin')
        reference(gate['source_authoring_publication'], source.CLOSED434)
        return gate['catalogue_publication']
    need(type(inventory.get('schema_version')) is int and inventory['schema_version'] == 1 and
         'source_authoring_publication' not in inventory and 'catalogue_publication' not in inventory and
         inventory['original407_publication'] == gate['original407_publication'], 'legacy_schema1_origin')
    return gate['original375_publication']


def admitted_data(gate, inventory, load, git_oid):
    """All35602 real source bytes must already be published in the selected Bin."""
    from closed_p7_projection import member
    need(inventory.get('kind') == 'axone_full_P7_compute_derivative_projection' and
         type(inventory.get('configuration_files')) is int and inventory['configuration_files'] == 35602 and
         all(inventory.get(key) is False for key in ('scientific_P7_admitted', 'models_executed', 'compiler_executed')),
         'full_source_derivative_inventory')
    publication = data_origin(gate, inventory)
    refs = inventory['files']; need(type(refs) is dict and len(refs) == 35602, 'all35602_published_members')
    expected_bytes = 0
    for name, ref in refs.items():
        member(name)
        need(type(ref) is dict and set(ref) == {'bytes', 'sha256'} and type(ref['bytes']) is int and
             0 < ref['bytes'] <= MIB and type(ref['sha256']) is str and re.fullmatch('[0-9a-f]{64}', ref['sha256']),
             'bounded_source_inventory')
        expected_bytes += ref['bytes']
    need(type(inventory.get('source_bytes')) is int and inventory['source_bytes'] == expected_bytes,
         'source_byte_total')
    selectors = {}
    for name, ref in refs.items():
        raw = load(name)
        need(type(raw) is bytes and b'\r' not in raw and
             dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == ref, 'physical_source_changed')
        oid = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        need(git_oid(name) == oid, 'config_not_exactly_published_in_selected_Bin')
        if name in (INDEX, CONTROL, PRED): selectors[name] = json.loads(raw)
    need(set(selectors) == {INDEX, CONTROL, PRED}, 'full_selectors_and_schema5')
    predecessor = dict(workspace_path=PRED, **refs[PRED])
    need(predecessor == gate['predecessor_record'] and
         predecessor == inventory['derivative_summary']['source_predecessor_record'], 'same_schema5_predecessor')
    index, control, pred = (selectors[name] for name in (INDEX, CONTROL, PRED))
    need(index['scope'] == 'all-310-parents-v1' and type(index['model_count']) is int and index['model_count'] == 310 and
         type(index['task_count']) is int and index['task_count'] == 16740 and
         type(pred['schema_version']) is int and pred['schema_version'] == 5 and
         pred['accounted_parent_catalog'] == index['accounted_parent_catalog'] and
         pred['accounted_publication_record'] == publication and
         pred['accounted_parent_catalog']['p6_full_numeric_completion'] is False, 'same_full_accounted310_boundary')
    summary = inventory['derivative_summary']
    need(summary['unchanged_scientific_files'] == 33858 and summary['scientific_conditions_unchanged'] == 16740 and
         summary['parent_bindings_unchanged'] == 310 and summary['partial_numeric_parents'] == 10 and
         summary['p6_full_numeric_completion'] is False and summary['scientific_P7_admitted'] is False,
         'unchanged_scientific_scope')
    return dict(kind='axone_full_P7_published_data_admission', schema_version=1,
        configuration_files=35602, source_bytes=expected_bytes, parent_count=310, scientific_cases=16740,
        partial_numeric_parents=10, p6_full_numeric_completion=False, scientific_P7_admitted=False,
        listing=dict(kind='axone_full_bound_p7_listing', schema_version=1,
            index_record=dict(workspace_path=INDEX, **refs[INDEX]),
            control_plan_record=dict(workspace_path=CONTROL, **refs[CONTROL])))


def build_policy(base, own, frozen_cpp, identity, data):
    """Preserve accepted compiler/toolchain settings; change explicit source/data scope."""
    need(base['compiled_base_root'] == BASE_ROOT and
         all(base.get(key) is False for key in ('test_bodies_allowed', 'training_allowed', 'calibration_allowed')) and
         'retained_preparation' not in base and identity['execution_root'] == own['root_commit'] and
         identity['bin_commit'] == own['bin_commit'] and data['configuration_files'] == 35602 and
         data['parent_count'] == 310 and data['scientific_cases'] == 16740 and
         data['p6_full_numeric_completion'] is False, 'explicit_full_bound_build_inputs')
    result = copy.deepcopy(base)
    result.update(full_bound_build_allowed=True, frozen_test_source=copy.deepcopy(frozen_cpp),
        bound_p7_listing=copy.deepcopy(data['listing']), common_corpus=common.specification(own['bin_commit']),
        corpus_scopes=list(common.SCOPES), case_ids=[], full_P7_accepted=False,
        global_accounted_catalog_supplied=False,
        scope='First full data-bound P7 compile/listing against SDK686 libraries and frozen373 Tests; no test bodies')
    return result


def execute(*, prepare, compile_and_list, recheck):
    """No compiler before source admission; retain a later failure without retry."""
    admitted = prepare()
    recheck(admitted)
    result = compile_and_list(admitted)
    need(result.get('complete') is True and result.get('new_native_TU_compiled') is True and
         result.get('new_executable_linked') is True and result.get('compiled_base_root') == BASE_ROOT and
         result.get('test_bodies_executed') is False and result.get('training_performed') is False and
         result.get('calibration_performed') is False and type(result.get('model_calculate_calls')) is int and
         result['model_calculate_calls'] == 0 and result.get('full_P7_accepted') is False,
         'actual_build_not_model_execution')
    listed = result['linked_bound_p7_inventory']
    need(listed['complete'] is True and listed['scientific_cases'] == 16740 and listed['control_cases'] == 11 and
         listed['total_cases'] == 16751 and listed['test_bodies_executed'] is False and
         listed['scientific_P7_admitted'] is False, 'all_full_bound_linked_ids')
    try:
        recheck(admitted)
    except Exception as error:
        raise CompletedBuildReadbackFailure(result, error) from error
    return result


class CompletedBuildReadbackFailure(ValueError):
    """The build exists; a later metadata failure must never request recompilation."""
    def __init__(self, result, cause):
        super().__init__('full_bound_P7_postbuild_readback_failed: '+str(cause))
        self.completed_build_result = result
