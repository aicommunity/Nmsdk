"""Select a frozen accepted Tests scope independently of new control/data Git.

No compiler or simulation. Actual parent admission remains with P7 authoring,
the bound build controller and each Native gate, never this source selector.
"""
import re

CPP_ROOT='4bd84ca765e4967d3cc3cab9c016a2702af1ff8e'
CPP_BIN='3bfa7aeb3730caff3182da8e6e8e0367a54fbad9'
BASE_ROOT='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
SCOPE='Tests/Integration'


def need(value,reason):
    if not value:raise ValueError('native_extension_sources_'+reason)


def commit(value):
    need(type(value) is str and re.fullmatch('[0-9a-f]{40}',value),'git_commit')
    return value


def select(own,policy,*,bound,tree,gitlink):
    control=commit(own['root_commit']);data=commit(own['bin_commit'])
    split='frozen_test_source' in policy
    need(split==('bound_p7_listing' in policy),'explicit_bound_p7_mode')
    if not split:
        return dict(control_root_commit=control,cpp_root_commit=control,bin_commit=data,
                    scope=SCOPE,frozen_cpp_scope_reused=False,source_selection_is_native_admission=False)
    frozen=policy['frozen_test_source']
    need(frozen['kind']=='axone_closed_cpp_test_scope' and frozen['schema_version']==1 and
         frozen['root_commit']==CPP_ROOT and frozen['bin_commit']==CPP_BIN and frozen['scope']==SCOPE,
         'accepted_cpp_origin')
    need(gitlink(CPP_ROOT,'Bin')==CPP_BIN and tree(CPP_ROOT,SCOPE)==commit(frozen['tree_oid']), 'cpp_git_scope')
    owner=bound(frozen['accepted_owner']);proof=bound(frozen['accepted_proof'])
    job=owner['owned_job']
    need(owner['finished'] is True and owner['complete'] is True and owner['verification']==frozen['accepted_proof'] and
         job['execution']=='completed' and job['returncode']==0 and job['validity']=='valid' and
         job['all_processes_closed'] is True and job['descendants_terminated'] is False,'closed_cpp_build')
    need(proof['kind']=='axone_composite_native_test_extension_build' and proof['complete'] is True and
         proof['root_commit']==CPP_ROOT and proof['bin_commit']==CPP_BIN and proof['compiled_base_root']==BASE_ROOT and
         proof['base_sdk_unchanged'] is True and proof['base_build_inputs_unchanged'] is True and
         proof['new_native_TU_compiled'] is True and proof['new_executable_linked'] is True and
         proof['linked_cold_import_cases']==10,'actual_cpp_build_origin')
    need(proof['test_bodies_executed'] is False and proof['actual_cold_import_executed'] is False and
         proof['model_calculate_calls']==0 and proof['full_P7_accepted'] is False,'build_not_scientific_evidence')
    inventory=bound(frozen['accepted_inventory'])
    files=inventory['root']
    need(type(files) is dict and files and all(type(name) is str and name.startswith(SCOPE+'/') and
         '..' not in name.split('/') and '\\' not in name and type(ref['bytes']) is int and
         0<=ref['bytes']<=1024**2 and re.fullmatch('[0-9a-f]{64}',ref['sha256']) for name,ref in files.items()),
         'accepted_cpp_inventory')
    return dict(control_root_commit=control,cpp_root_commit=CPP_ROOT,cpp_bin_at_origin=CPP_BIN,
        bin_commit=data,scope=SCOPE,cpp_tree_oid=frozen['tree_oid'],frozen_cpp_scope_reused=True,
        accepted_build_owner=frozen['accepted_owner'],accepted_build_proof=frozen['accepted_proof'],
        accepted_cpp_inventory=frozen['accepted_inventory'],expected_cpp_files=files,
        source_selection_is_native_admission=False)


def materialized(selected,files):
    if selected['frozen_cpp_scope_reused']:
        need(files==selected['expected_cpp_files'],'materialized_cpp_differs_from_accepted_scope')
    return {key:value for key,value in selected.items() if key!='expected_cpp_files'}
