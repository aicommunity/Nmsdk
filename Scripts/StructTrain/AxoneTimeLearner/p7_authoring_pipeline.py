"""Complete post-publication P7 authoring, without compilation or model calls."""
import hashlib
import json
from pathlib import Path, PurePosixPath

import bind_robustness_batches as bindings
import bound_p7_authoring as authoring
import robustness_runtime_projection as runtime

CPP_PATHS = (
    'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
    'Tests/Integration/Support/AxoneRobustnessWindow.inc',
    'Tests/Integration/Support/AxoneRobustnessWindowPlan.h',
    'Tests/Integration/Support/AxoneRetainedP7ParentPlan.h',
    'Tests/Integration/Support/AxoneAccountedParentReference.h',
    'Tests/Integration/Support/AxoneAccountedParentCatalogPlan.h',
    'Tests/Integration/Support/AxoneRetainedPostCalImportPlan.h',
    'Tests/Integration/Support/AxoneRetainedPostCalP7ParentPlan.h',
    'Tests/Integration/Support/AxoneStudyArtifacts.h',
)


def need(value, reason):
    if not value:
        raise ValueError('P7_authoring_pipeline_'+reason)


def cpp_equivalence(current, frozen, declared_paths, accepted_inventory):
    """Only the nine declared CPP dependencies, never equivalence of whole HEADs."""
    need(set(declared_paths) == set(CPP_PATHS) and len(declared_paths) == len(CPP_PATHS), 'exact_declared_cpp_dependencies')
    observed = {}
    for name in CPP_PATHS:
        old, new = frozen(name), current(name)
        need(type(old) is bytes and type(new) is bytes and 0 < len(old) <= 1024**2, 'bounded_cpp_source')
        ref = dict(bytes=len(old), sha256=hashlib.sha256(old).hexdigest())
        need(ref == accepted_inventory[name] and new == old, 'cpp_source_differs_from_accepted373')
        observed[name] = ref
    return dict(kind='axone_P7_declared_cpp_source_equivalence', schema_version=1,
                declared_cpp_files=len(observed), records=observed,
                entire_current_tests_scope_equivalent=False, numerical_equivalence_claimed=False,
                compiler_executed=False, model_executed=False, scientific_P7_admitted=False)


def prepare(*, data, request, inputs, seal, codec, reader, scientific_load, shared_records,
            root_commit, bin_commit, capacity_policy, external_inputs, source_recheck):
    """Recheck every full parent and all frozen inputs before returning files."""
    need(request.get('scope') == bindings.FULL and request.get('accounted_parent_catalog') is not None and
         request.get('accounted_publication_record') is not None, 'full_closed_catalogue_required')
    source_recheck()
    parents, bound, gate = authoring.bind_request(data, request, inputs, seal, codec, reader)
    need(gate is not None and len(parents) == 310, 'actual310_handoff_required')
    files = runtime.projection_files(bound, scientific_load, shared_records,
                                     root_commit, bin_commit, capacity_policy, external_inputs)
    for item, parent in zip(request['parents'], parents):
        need(bindings.resolve_parent(data, item, inputs, seal, codec, reader) == parent,
             'full_parent_changed_during_projection')
    authoring.unchanged(gate)
    source_recheck()
    return files


def write_projection(files, output):
    """Write an entirely new source projection after all admission/readback checks."""
    output = Path(output)
    need(not output.exists() and not output.is_symlink() and not output.is_junction(), 'fresh_projection_directory')
    need(type(files) is dict and len(files) == 35601, 'all35601_source_files')
    inventory = {}
    for name, raw in files.items():
        path = PurePosixPath(name)
        need(type(name) is str and name.startswith(bindings.BASE) and '\\' not in name and
             not path.is_absolute() and '..' not in path.parts and str(path) == name, 'projection_member_path')
        need(type(raw) is bytes and 0 < len(raw) <= 1024**2 and b'\r' not in raw and
             bindings.encode(json.loads(raw)) == raw, 'canonical_bounded_configuration')
        inventory[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    index = json.loads(files[bindings.OUTPUT+'index.json'])
    groups = json.loads(files[bindings.BASE+'window-group-plan-v1/index.json'])
    control = json.loads(files[bindings.BASE+'window-control-v1/plan.json'])
    need(index['scope'] == bindings.FULL and (index['model_count'], index['task_count'], len(index['shards'])) ==
         (310, 16740, 66) and groups['group_count'] == len(groups['groups']) == 1674 and
         control['source_model_count'] == 310 and control['source_task_count'] == 16740 and
         control['case_ids'] == ['serial_0', *['parallel_'+str(i) for i in range(10)]], 'full_projection_inventory')
    need(index['accounted_parent_catalog']['p6_full_numeric_completion'] is False and
         index['accounted_parent_catalog']['partial_numeric_parent_count'] == 10 and
         index['scientific_matrix_complete'] is False and index['native_resource_admission_complete'] is False,
         'source_projection_is_not_scientific_completion')
    output.mkdir()
    for name, raw in files.items():
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        need(authoring.record(path) == inventory[name], 'written_configuration_readback')
    return dict(kind='axone_full_P7_authoring_projection', schema_version=1, files=inventory,
                configuration_files=len(files), source_bytes=sum(row['bytes'] for row in inventory.values()),
                parent_count=310, scientific_cases=16740, group_count=1674, control_aliases=11,
                real_model_execution_performed=False, compiler_executed=False,
                scientific_P7_admitted=False, quantity_reservations_created=False)
