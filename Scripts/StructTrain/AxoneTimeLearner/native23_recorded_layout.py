"""Read the inherited C++ Save directory without changing archived names.

AxoneNativeProbeCheck::Save uses AxoneNativeProbe/<current_test_info.name>/.
The caller binds this rule to the compiled source. JUnit suite names remain
unchanged. All physical case readers and their numerical checks are reused.
"""
from Scripts.StructTrain.AxoneTimeLearner.native23_closed_composition import (
    EXPECTED, SUITES, audit_cases, declaration, need, safe_member)


def recorded_names(file_names):
    need(type(file_names) is list and len(set(file_names)) == len(file_names),
         'recorded_unique_members')
    by_name = {full.split('.')[1]: full.split('.')[0] for full in EXPECTED}
    need(len(by_name) == len(EXPECTED), 'recorded_unique_test_names')
    mapping = {}
    for name in file_names:
        parts = safe_member(name).parts
        need(len(parts) == 3 and parts[0] == 'AxoneNativeProbe' and
             parts[1] in by_name and by_name[parts[1]] in SUITES[1:],
             'recorded_exact_save_layout')
        virtual = by_name[parts[1]]+'/'+parts[1]+'/'+parts[2]
        need(virtual not in mapping, 'recorded_duplicate_virtual_member')
        mapping[virtual] = name
    return mapping


def audit_recorded_cases(policy, file_names, load_json, load_csv, junit, *, native_runtime_profile=False,
                         unbound_cal_tree=False):
    declaration(policy)
    mapping = recorded_names(file_names)
    options = dict(native_runtime_profile=True) if native_runtime_profile else {}
    if unbound_cal_tree:options['unbound_cal_tree'] = True
    result = audit_cases(policy, list(mapping),
        lambda name: load_json(mapping[name]), lambda name: load_csv(mapping[name]), junit,**options)
    result['recorded_directory_layout'] = dict(
        kind='inherited_axone_native_probe', original_names_preserved=True,
        mapped_members=len(mapping), mapping=mapping,
        junit_suite_names_unchanged=True, numerical_case_readers_unchanged=not native_runtime_profile,
        actual_two_soma_and_exact_delay_profile=native_runtime_profile)
    return result
