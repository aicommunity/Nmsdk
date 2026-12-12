"""Join closed engineering outcomes; never admit a scientific runtime by flags.

Call only on byte-bound archived documents after original-host closure. This
pure DATA-free check is one part of admission; ownership, source/runtime and
publication joins remain the caller's separate obligations.
"""
from .native_evidence import require
from .model_identity import canonical_model_sha256 as digest
from .dendr_training_phase_budget import validate as validate_budget

GIB = 1024**3


def _integer(value, expected, reason):
    require(type(value) is int and value == expected, 'runtime_qualification_'+reason)


def _true(value, reason):
    require(value is True, 'runtime_qualification_'+reason)


def _closed_terminal(value, name):
    require(type(value) is dict and value.get('execution') == 'completed' and
        value.get('validity') == 'valid' and value.get('source_unchanged') is True,
        'runtime_qualification_'+name+'_not_positive_closed_result')
    _integer(value.get('scientific_Train_calls'), 0, name+'_not_engineering_only')
    _integer(value.get('technical_retry_slots_consumed'), 0, name+'_consumed_retry')
    require(value.get('new_runtime_admitted') is False,
        'runtime_qualification_'+name+'_premature_runtime_admission')


def _native_execution(value):
    require(value.get('execution') == 'completed' and type(value.get('returncode')) is int and
        value['returncode'] == 0 and value.get('all_processes_closed') is True and
        value.get('runtime_provenance') == 'loaded_files_captured' and
        value.get('ownership_scope') == 'bound_cgroup',
        'runtime_qualification_passive_execution_not_closed')


def _memory(value):
    require(value.get('kind') == 'timelearner_closed_cgroup_resource_usage' and
        value.get('schema_version') == 2 and value.get('includes_observer') is True and
        value.get('observer_kept_cgroup_alive') is True,
        'runtime_qualification_missing_bound_memory_evidence')
    kernel = value['kernel_values']
    peak = kernel.get('memory.peak')
    require(type(peak) is str and peak.isdigit() and 0 < int(peak) <= 12*GIB,
        'runtime_qualification_passive_memory_peak')
    events = kernel.get('memory.events')
    require(type(events) is str, 'runtime_qualification_missing_memory_events')
    lines = [line.split() for line in events.splitlines()]
    require(lines and all(len(row) == 2 and row[1].isdigit() for row in lines) and
        len({row[0] for row in lines}) == len(lines), 'runtime_qualification_malformed_memory_events')
    parsed = dict(lines)
    require(all(parsed.get(key) == '0' for key in ('oom', 'oom_kill', 'oom_group_kill')),
        'runtime_qualification_oom_event')
    return int(peak)


def audit(gates, passive, cli, maximum, expected_test_ids, phase_policy):
    """Reject partial/contradictory engineering results without running a model.

    expected_test_ids comes from the independently checked four-file source
    inventory, not from a result's own test counter. No acceptance or scientific
    criterion is inferred from this metadata join alone.
    """
    validate_budget(phase_policy)
    require(type(expected_test_ids) is list and len(expected_test_ids) == 581 and
        all(type(x) is str and '/' in x for x in expected_test_ids) and
        len(set(expected_test_ids)) == 581, 'runtime_qualification_source_inventory')
    require(gates.get('all_passed') is True and gates.get('batch_sizes') == [200,200,181] and
        all(type(n) is int for n in gates['batch_sizes']),
        'runtime_qualification_not_three_complete_batches')
    _integer(gates.get('scientific_Train_calls'), 0, 'gates_not_engineering_only')
    require(gates.get('new_runtime_admitted') is False, 'runtime_qualification_gates_premature_runtime_admission')
    _integer(gates.get('tests'), 581, 'gate_count')
    _integer(gates.get('fixture_cases'), 10, 'full_recorded_fixture_count')
    cases = gates.get('cases')
    require(type(cases) is list and len(cases) == 581 and
        len({c['test_id'] for c in cases}) == 581 and
        {c['test_id'] for c in cases} == set(expected_test_ids),
        'runtime_qualification_exact_source_test_union')
    for case in cases:
        inventory = case['inventory']
        require(inventory.get('assertion_status') == 'passed' and
            inventory.get('failed_test_ids') == [] and
            type(inventory.get('expected')) is int and inventory['expected'] == 1 and
            type(inventory.get('observed')) is int and inventory['observed'] == 1 and
            type(inventory.get('sha256')) is str and len(inventory['sha256']) == 64 and
            all(c in '0123456789abcdef' for c in inventory['sha256']),
            'runtime_qualification_individual_XML_not_passed')
        _true(case['closure'].get('all_processes_closed'), 'individual_gate_not_closed')
    python = gates['Python_result']
    for key, count in (('tests',18),('passed',18),('returncode',0)):
        _integer(python.get(key), count, 'Python_'+key)

    _closed_terminal(passive, 'passive')
    _true(passive.get('qualification_581_rechecked'), 'passive_missing_581_join')
    _integer(passive.get('stream_contracts_passed'), 7, 'stream_contracts')
    _true(passive.get('all_synthetic_values_checked'), 'passive_values_not_checked')
    require(passive.get('valid_training_archive') is False,
        'runtime_qualification_passive_payload_is_not_service_history')
    measurements = passive.get('measurements')
    expected_loads = {(1,256),(1,2048),(4,256),(4,2048)}
    require(type(measurements) is list and len(measurements) == 4 and
        {(r['channels'],r['trials']) for r in measurements} == expected_loads,
        'runtime_qualification_four_distinct_memory_loads')
    peaks = {}
    for row in measurements:
        channels, trials = row['channels'], row['trials']
        require(type(channels) is int and type(trials) is int,
            'runtime_qualification_load_dimensions')
        _native_execution(row['execution'])
        peak = _memory(row['resource_usage'])
        proof = row['audit']
        require(proof.get('kind') == 'dendr_timelearner2_synthetic_payload_full_stream_audit' and
            type(proof.get('schema_version')) is int and proof['schema_version'] == 1 and
            proof.get('primary_encoding') == 'zlib-rfc1950-base64-v1' and
            proof.get('valid_training_archive') is False and
            proof.get('scientific_model_export_qualified') is False and
            proof.get('all_blob_hashes_checked') is True and
            proof.get('all_synthetic_rows_and_channels_checked') is True,
            'runtime_qualification_missing_full_compressed_stream_audit')
        for key, count in (('trials',trials),('channels',channels),('frames',trials*30001),
                ('potential_values',trials*30001*channels),('native_model_calls',0)):
            _integer(proof.get(key), count, 'stream_'+key)
        peaks[str(channels)+'-'+str(trials)] = peak

    _closed_terminal(cli, 'CLI')
    require(cli.get('failures') == [] and type(cli.get('cases')) is list and
        len(cli['cases']) == 2, 'runtime_qualification_CLI_failures_or_missing_case')
    _integer(cli.get('engineering_Train_launch_requests'), 2, 'CLI_launch_count')
    by_id = {r['case_id']:r for r in cli['cases']}
    require(set(by_id) == {'partial-classic25-f20000','search-branch480-f2000'},
        'runtime_qualification_CLI_exact_partial_and_search_cases')
    for identity, complete in (('partial-classic25-f20000',False),('search-branch480-f2000',True)):
        row = by_id[identity]
        require(row.get('execution') == 'completed' and row.get('validity') == 'valid' and
            row.get('production_cold_import_verified') is True and
            row['package'].get('reference_complete') is complete and
            row['package'].get('reason') in ('native_training_time_budget_exhausted',
                'native_composite_group_time_budget_exhausted','composite_attempt_time_budget_exhausted'),
            'runtime_qualification_CLI_stop_boundary_or_cold_import')
        _integer(row.get('final_windows'), 60 if complete else 0, 'CLI_final_windows')
        if complete:_integer(row.get('F60_frequency_hz'), 2000, 'CLI_F60_frequency')
        else:require(row.get('F60_frequency_hz') is None, 'runtime_qualification_CLI_unperformed_F60_frequency')
        _integer(row.get('scientific_Train_calls'), 0, 'CLI_case_scientific_Train')
        _integer(row.get('engineering_Train_CLI_calls'), 1, 'CLI_case_launches')
        _integer(row.get('technical_retry_slots_consumed'), 0, 'CLI_case_retry')

    _closed_terminal(maximum, 'maximum_history')
    for key in ('production_cold_import_verified','maximum_valid_export_qualified','F60_20000_qualified'):
        _true(maximum.get(key), 'maximum_'+key)
    history = maximum['actual_history']
    for key, count in (('groups',341),('trials',2046),('frames',61382046)):
        _integer(history.get(key), count, 'maximum_'+key)
    _true(history.get('reference_complete'), 'maximum_original_references_incomplete')
    _integer(maximum.get('final_windows'), 60, 'maximum_F60_windows')
    for key in ('engineering_Train_CLI_calls','engineering_preflight_CLI_calls','cold_export_CLI_calls','F60_CLI_calls'):
        _integer(maximum.get(key), 1, 'maximum_'+key)
    size = maximum['source_file'].get('size')
    require(type(size) is int and 0 < size <= GIB,
        'runtime_qualification_maximum_production_transport_size')
    return dict(kind='dendr_timelearner2_engineering_qualification_metadata_join',schema_version=1,
        metadata_requirements_satisfied=True,Native_tests=581,Python_tests=18,recorded_fixture_cases=10,
        passive_peak_bytes=peaks,maximum_history_groups=341,maximum_history_trials=2046,
        maximum_history_frames=61382046,partial_and_complete_CLI_stops_checked=True,
        phase_policy=phase_policy,input_canonical_sha256={k:digest(v) for k,v in
            (('gates',gates),('passive',passive),('CLI',cli),('maximum',maximum))},
        Native_calls=0,scientific_Train_calls=0,runtime_admitted=False,candidate_profile_admitted=False,
        remaining=['Archived byte and replica joins','Fresh original-host closure and lease checks',
            'Same source/runtime identity across all qualifications','Scientific worker and coordinator integration'])
