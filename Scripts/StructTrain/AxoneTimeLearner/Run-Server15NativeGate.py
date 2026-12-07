"""Run the declared axon subset through the existing owned Windows native gate."""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

OBSERVATION_COUNTS = {
    "axone_feedback_first_reference_runtime_contract": 7,
    "axone_interleaved_packet_readiness_runtime_contract": 21,
    "axone_interleaved_startup_targeted_contract": 17,
    "axone_shared_m4_runtime_contract": 80,
    "axone_bank_feedback_targeted_contract": 13,
    "axone_shared_training_foundations_contract": 216,
    "axone_interleaved_foundations_contract": 195,
    "axone_private_peer_foundations_contract": 175,
    "axone_controller_feedback_foundations_contract": 153,
    "axone_main_physical_recovery_contract": 10,
    'axone_robustness_window_control_contract': 11,
    "axone_arbor_training_binding_contract": 14,
    "axone_arbor_managed_sequence_contract": 10,
    "axone_arbor_managed_sequence_foundations_contract": 24,
    "axone_arbor_local_retention_contract": 13,
    "axone_arbor_local_retention_foundations_contract": 98,
    "axone_arbor_local_sequence_contract": 17,
    "axone_arbor_local_sequence_foundations_contract": 115,
    "axone_archive_lineage_journal_contract": 2,
    "axone_conduction_operating_envelope_contract": 468,
    "axone_conduction_operating_envelope_admission_contract": 5,
    "axone_conduction_operating_envelope_runtime_contract": 468,
    "axone_trained_arbor_growth_foundations_contract": 120,
    "axone_trained_arbor_growth_contract": 50,
    "axone_trained_arbor_growth_admission_contract": 6,
    "axone_trained_arbor_transfer_contract": 50,
    "axone_arbor_binding_contract": 8,
    "axone_trained_arbor_transfer_admission_contract": 5,
    "axone_arbor_attachment_contract": 15,
    "axone_arbor_attachment_foundations_contract": 106,
    "axone_shared_delay_transaction_contract": 14,
    "axone_arbor_transaction_foundations_contract": 91,
    "axone_arbor_foundations_contract": 77,
    "axone_arbor_readout_contract": 17,
    "axone_arbor_sandbox_contract": 12,
    "axone_arbor_archive_contract": 13,
    "axone_tree_dependency_contract": 13,
    "axone_shared_delay_authority_contract": 22,
    "axone_long_stream_readout_contract": 10,
    "axone_main_training_admission_contract": 9,
    "axone_main_evaluation_contract": 260,
    "axone_all_spans_local_m4_evaluation_contract": 50,
    "axone_all_spans_local_m4_evaluation_admission_contract": 5,
    "axone_local_m4_initialization_contract": 11,
    "axone_all_spans_local_m4_initialization_contract": 50,
    "axone_all_spans_local_m4_span_training_contract": 11,
    "axone_main_training_contract": 260,
    "axone_dendritic_policy_contract": 223,
    "axone_foundation_integration_contract": 143,
    "axone_source_binding_integration_contract": 107,
    "axone_binding_identity_contract": 74,
    "axone_event_assignment_contract": 10, "axone_factory_diagnostic_contract": 9,
    "axone_local_timing_rule_contract": 11, "axone_regeneration_comparison_contract": 54,
    "axone_historical_source_clock_contract": 15, "axone_stabilized_burst_contract": 60,
    "axone_manual_synchronization_contract": 15, "axone_terminal_controller_contract": 8,
    "axone_recovery_diagnostic_contract": 72,
    "axone_ideal_receiver_contract": 4,
    "axone_recovery_followup_burst_contract": 72,
    "axone_measured_verification_contract": 28,
    "axone_receiver_edit_contract": 8,
    "axone_external_probe_contract": 10,
    "axone_recovery_alternative_screen_contract": 12,
    "axone_recovery_alternative_confirmation_contract": 60,
    "axone_managed_training_contract": 34,
    "axone_recovery_convergence_contract": 18,
    "axone_managed_m4_pilot_contract": 6,
    "axone_native_probe_cost_contract": 13,
    "axone_native_probe_cost_logging_contract": 14,
    "axone_common_input_corpus_contract": 10,
    "axone_common_conditions_contract": 14,
    "axone_canonical_pilot_contract": 2,
    "axone_main_evaluation_admission_contract": 6,
    "axone_main_evaluation_admission_v3_contract": 9,
    "axone_main_evaluation_admission_v4_contract": 17,
    "axone_main_evaluation_admission_v5_contract": 25,
    "dendritic_main_training_admission_contract": 9,
    "axone_local_m4_training_contract": 12,
    "axone_local_m4_evaluation_contract": 12,
    "axone_canonical_metadata_contract": 1,
    "passive_dendritic_transfer_contract": 36,
    "axone_qt_json_immutability_contract": 13,
    "axone_uniform_node_profile_contract": 4,
    "axone_typed_source_guard_contract": 40,
    "axone_native_readout_contract": 16,
    "axone_native_readout_v2_contract": 17,
    "axone_network_archive_contract": 47,
    "axone_local_training_contract": 53,
    "axone_local_feedback_observer_contract": 61,
    "axone_local_m4_observer_control_contract": 1,
    "axone_learned_readout_contract": 58,
    "axone_threshold_calibration_contract": 63,
}

P7_KIND = 'axone_robustness_window_batch_contract'
P7_CONTROL_KIND = 'axone_robustness_window_control_contract'


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def require_executable_recipe(recipe: dict) -> None:
    require(recipe.get("runtime_execution_allowed", True) is True, "source_declaration_is_not_executable")


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(root: Path) -> dict:
    records = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink() and not path.is_junction(), "runtime_reparse_point")
        if path.is_file():
            stat = path.stat()
            records[path.relative_to(root).as_posix()] = {"size": stat.st_size, "sha256": sha(path)}
    return records


def compiler_record(cache: Path, file_record) -> tuple[dict, dict]:
    fields = {}
    for line in cache.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"(CMAKE_CACHE_(?:MAJOR|MINOR|PATCH)_VERSION):[^=]+=(.*)", line)
        if match:
            fields[match[1]] = match[2]
    require(len(fields) == 3, "cmake_cache_version_missing")
    version = ".".join(fields["CMAKE_CACHE_" + key + "_VERSION"] for key in ("MAJOR", "MINOR", "PATCH"))
    info = cache.parent / "CMakeFiles" / version / "CMakeCXXCompiler.cmake"
    matches = re.findall(r'^set\(CMAKE_CXX_COMPILER "([^"]+)"\)$',
                         info.read_text(encoding="utf-8"), re.MULTILINE)
    require(len(matches) == 1, "cmake_resolved_compiler_ambiguous")
    compiler = Path(matches[0]).resolve(strict=True)
    require(compiler.is_absolute() and compiler.is_file(), "cmake_resolved_compiler_missing")
    return file_record(compiler), file_record(info)


def declared_tests(recipe: dict, cpp: str, partition: str) -> list[str]:
    if recipe.get('kind') == P7_CONTROL_KIND:
        from Scripts.StructTrain.AxoneTimeLearner.robustness_window_control import declared_tests as control_tests
        return control_tests(recipe, partition)
    if recipe.get('kind') == P7_KIND:
        from Scripts.StructTrain.AxoneTimeLearner.robustness_native_contract import declared_tests as p7_tests
        return p7_tests(recipe, partition)
    if recipe.get("kind") in OBSERVATION_COUNTS:
        require(recipe.get("schema_version") == 1 and partition == "all", "invalid_observation_contract")
        tests = recipe["expected_test_ids"]
        count = OBSERVATION_COUNTS[recipe["kind"]]
        require(len(tests) == count and len(set(tests)) == count, "observation_inventory_changed")
        return tests
    require(recipe.get("kind") == "axone_native_contract_inputs" and recipe.get("schema_version") == 1,
            "unsupported_axon_native_contract")
    groups = {
        "lifecycle": ["AxoneLifecycle." + name for name in recipe["lifecycle_cases"]] +
            ["AxoneTreeTopology." + name for name in re.findall(r"TEST\(AxoneTreeTopology,\s*(\w+)\)", cpp)],
        "linear": [case["gtest_filter"] for case in recipe["cases"] if not case["id"].startswith("tree_equivalence_")],
        "tree": [case["gtest_filter"] for case in recipe["cases"] if case["id"].startswith("tree_equivalence_")],
    }
    groups["delay"] = [case["gtest_filter"] for case in recipe["cases"] if case["carrier"] == "NAxoneDelay"]
    require(len(groups["lifecycle"]) == len(recipe["lifecycle_cases"])+3 and
            len(groups["linear"]) == 45 and len(groups["tree"]) == 6 and len(groups["delay"]) == 15,
            "axon_native_contract_inventory_changed")
    selected = sum((groups[name] for name in ("lifecycle", "linear", "tree")), []) if partition == "all" else groups[partition]
    require(len(selected) == len(set(selected)), "duplicate_axon_test_identity")
    return selected


def verify_volume(data: Path, marker: dict) -> None:
    serial, maximum, flags = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
    filesystem = ctypes.create_unicode_buffer(64)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.GetVolumeInformationW
    query.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
                      ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
                      ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR, wintypes.DWORD]
    query.restype = wintypes.BOOL
    require(data.anchor.upper() == "E:\\", "server15_e_data_drive_required")
    if not query(data.anchor, None, 0, ctypes.byref(serial), ctypes.byref(maximum),
                 ctypes.byref(flags), filesystem, len(filesystem)):
        raise ctypes.WinError(ctypes.get_last_error())
    require(filesystem.value == "NTFS" and f"{serial.value:08X}" == marker["volume_serial"],
            "axon_data_volume_identity_changed")


def run(args) -> dict:
    require(os.name == "nt" and socket.gethostname().upper() == "AQUA3060", "server15_windows_required")
    data = args.data_root.resolve(strict=True)
    marker = json.loads((data / "archive.root.json").read_bytes())
    require(marker.get("kind") == "nmsdk_axone_timelearner_data_root" and marker.get("schema_version") == 1 and
            marker.get("archive_id") == args.archive_id and marker.get("file_system") == "NTFS" and
            Path(marker["authoritative_root"]).resolve(strict=True) == data and
            marker.get("computer") == "AQUA3060", "axon_data_root_identity_mismatch")
    verify_volume(data, marker)
    source, runtime, cache, protocol = [path.resolve(strict=True) for path in
                                       (args.source_root, args.runtime, args.cache, args.protocol)]
    output = args.output.resolve()
    require(output.is_relative_to(data) and output != data and not output.exists() and
            not output.is_relative_to(source) and not output.is_relative_to(runtime),
            "fresh_external_gate_output_required")
    output.mkdir(parents=True, exist_ok=False)
    producer = Path(__file__).resolve(strict=True)
    producer_before = {"path": str(producer), "sha256": sha(producer), "size": producer.stat().st_size}
    result = {"kind": "axone_server15_native_gate", "schema_version": 1,
              "source_commit": args.expected_root_commit, "partition": args.partition,
              "selected_test_id": args.case_id,
              "archive_id": args.archive_id, "scientific_verdict": None,
              "complete": False, "native_checks_passed": False}
    output_guard = None
    try:
        require(not any(path.is_symlink() or path.is_junction() for path in
                        (data, source, runtime, output)), "axon_gate_reparse_root")
        def git(*arguments: str) -> str:
            return subprocess.check_output(["git", "-C", str(source), *arguments],
                creationflags=subprocess.CREATE_NO_WINDOW).decode("utf-8").strip()
        require(git("rev-parse", "HEAD") == args.expected_root_commit, "unexpected_compiled_source_revision")
        require(not git("status", "--porcelain", "--untracked-files=all"), "dirty_or_untracked_sdk_source")
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import (
            source_closure, file_record, build_flags, runtime_content_identity, digest_json)
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
        import Scripts.StructTrain.TimeLearner.windows_process as backend

        supervision = None
        supervision_profile = getattr(args, 'registered_supervision_profile', None)
        if supervision_profile is not None:
            # Only the explicitly qualified supervision package changes. All
            # source/protocol/condition checks below still use the frozen SDK.
            sys.path.insert(0,str(Path(__file__).parent))
            import registered_capture_supervision as registered
            import importlib.util
            adapter_path=source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
            adapter_spec=importlib.util.spec_from_file_location('registered_gate_archive',adapter_path)
            adapter=importlib.util.module_from_spec(adapter_spec);adapter_spec.loader.exec_module(adapter)
            supervision=registered.admit(supervision_profile,source=source,protocol=protocol,
                selected_test_id=args.case_id,data=data,seal=adapter)
            run_native_gate=supervision.run_native_gate;backend=supervision.backend
            write_new(output/'registered-supervision-admission-before.json',supervision.registration)

        protocol_before = file_record(protocol)
        recipe = json.loads(protocol.read_bytes())
        require_executable_recipe(recipe)
        cohort_admission = None
        if recipe.get('kind') in ('axone_feedback_first_reference_runtime_contract','axone_interleaved_packet_readiness_runtime_contract','axone_interleaved_startup_targeted_contract','axone_shared_m4_runtime_contract','axone_bank_feedback_targeted_contract','axone_controller_feedback_foundations_contract','axone_private_peer_foundations_contract','axone_interleaved_foundations_contract','axone_shared_training_foundations_contract'):
            import importlib.util
            cohort_helper = {'axone_shared_m4_runtime_contract':'shared_m4_runtime_contract.py',
                             'axone_feedback_first_reference_runtime_contract':'feedback_first_reference_runtime_contract.py',
                             'axone_interleaved_packet_readiness_runtime_contract':'packet_readiness_runtime_contract.py',
                             'axone_interleaved_startup_targeted_contract':'startup_targeted_contract.py',
                             'axone_bank_feedback_targeted_contract':'bank_feedback_targeted_contract.py',
                             'axone_shared_training_foundations_contract':'shared_training_foundations_contract.py',
                             'axone_interleaved_foundations_contract':'interleaved_foundations_contract.py',
                             'axone_private_peer_foundations_contract':'private_peer_foundations_contract.py',
                             'axone_controller_feedback_foundations_contract':'cohort_foundations_contract.py'}[recipe['kind']]
            cohort_spec = importlib.util.spec_from_file_location('axon_cohort_gate_contract',
                producer.with_name(cohort_helper))
            cohort_contract = importlib.util.module_from_spec(cohort_spec)
            cohort_spec.loader.exec_module(cohort_contract)
            cohort_arguments = dict(data=data,runtime=runtime,cache=cache,wall_seconds=args.wall_seconds,
                memory_bytes=args.memory_bytes,partition=args.partition,case_id=args.case_id)
            cohort_admission = cohort_contract.admit_runtime(recipe,source,producer,**cohort_arguments)
            write_new(output/'cohort-foundations-admission-before.json',cohort_admission)
        if recipe.get('kind') in ('axone_arbor_local_sequence_contract','axone_arbor_local_sequence_foundations_contract'):
            from Scripts.StructTrain.AxoneTimeLearner import generate_arbor_local_sequence_contract as local_sequence
            require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/generate_arbor_local_sequence_contract.py'
                for r in recipe.get('source_records',[])),'arbor_local_sequence_verifier_not_declared')
            local_sequence.validate(recipe,source)
        if recipe.get('kind') in ('axone_arbor_local_retention_contract','axone_arbor_local_retention_foundations_contract'):
            from Scripts.StructTrain.AxoneTimeLearner import generate_arbor_local_retention_contract as local_retention
            require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/generate_arbor_local_retention_contract.py'
                for r in recipe.get('source_records',[])),'arbor_local_retention_verifier_not_declared')
            local_retention.validate(recipe,source)
        if recipe.get('kind') in ('axone_arbor_managed_sequence_contract','axone_arbor_managed_sequence_foundations_contract'):
            from Scripts.StructTrain.AxoneTimeLearner import generate_arbor_managed_sequence_contract as managed_sequence
            require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/generate_arbor_managed_sequence_contract.py'
                for r in recipe.get('source_records',[])),'arbor_managed_sequence_verifier_not_declared')
            managed_sequence.validate(recipe,source)
        require(getattr(args, 'p7_primary_claim', None) is None or recipe.get('kind') == P7_KIND,
                'P7_claim_requires_P7_recipe')
        if recipe.get("kind") in OBSERVATION_COUNTS or recipe.get('kind') == P7_KIND:
            for record in recipe["source_records"]:
                declared = (source / record["workspace_path"]).resolve(strict=True)
                require(declared.is_relative_to(source), "declared_source_outside_sdk")
                payload = declared.read_bytes().replace(b"\r\n", b"\n")
                require(len(payload) == record["canonical_lf_bytes"] and
                        hashlib.sha256(payload).hexdigest() == record["canonical_lf_sha256"],
                        "declared_event_assignment_source_changed")
            cpp_text = ""
        else:
            cpp_path = (source / recipe["test_source"]["path"]).resolve(strict=True)
            require(cpp_path.is_relative_to(source) and cpp_path.is_file() and
                    cpp_path.stat().st_size == recipe["test_source"]["bytes"] and
                    sha(cpp_path) == recipe["test_source"]["sha256"], "declared_native_test_source_changed")
            cpp_text = cpp_path.read_text(encoding="utf-8")
        expected = declared_tests(recipe, cpp_text, args.partition)
        if args.case_id is not None:
            require(args.case_id in expected, "selected_case_not_in_declared_partition")
            expected = [args.case_id]
        main_condition = None
        p7_parent_admission = None
        study_limits = None
        condition_path = getattr(args, 'main_condition', None)
        phase_path=getattr(args,'main_canonical_phase',None)
        require(phase_path is None or recipe.get('protocol_id')=='P4-main-axone-training-v3',
                'main_canonical_phase_requires_main_training_v3')
        require(recipe.get('kind') not in ('axone_main_training_contract','axone_main_evaluation_contract',
                'axone_all_spans_local_m4_evaluation_contract','axone_trained_arbor_transfer_contract',
                'axone_trained_arbor_growth_contract','axone_conduction_operating_envelope_runtime_contract',
                P7_KIND,P7_CONTROL_KIND) or condition_path is not None,
                'main_study_requires_one_guarded_condition')
        if recipe.get('kind') == P7_KIND:
            from Scripts.StructTrain.AxoneTimeLearner.robustness_native_contract import execution_scope
            execution_scope(recipe, getattr(args, 'native_group_ticket', None))
        if recipe.get('kind') == P7_CONTROL_KIND:
            from Scripts.StructTrain.AxoneTimeLearner.robustness_window_control import execution_scope as control_scope
            control_scope(recipe, args.case_id, getattr(args, 'native_group_ticket', None))
        require(recipe.get('kind')!='axone_conduction_operating_envelope_runtime_contract' or
                getattr(args,'native_group_ticket',None) is not None,'conduction_runtime_requires_owned_native_group')
        if condition_path is not None:
            from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard, validate_limits, guarded_selection
            from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity, record as capacity_record
            condition_path = condition_path.resolve(strict=True)
            require(condition_path.is_relative_to(source), 'main_condition_outside_frozen_sdk')
            relative = condition_path.relative_to(source).as_posix()
            require(any(r['workspace_path'] == relative for r in recipe['source_records']), 'main_condition_not_declared_by_protocol')
            main_condition = json.loads(condition_path.read_bytes())
            guarded_selection(recipe,main_condition,args.case_id)
            limits = main_condition['execution_limits']; validate_limits(limits)
            require(args.wall_seconds == limits['maximum_wall_seconds'] and args.memory_bytes == limits['maximum_memory_bytes'],
                    'main_condition_process_limits_disagree')
            require(main_condition['archive_id'] == args.archive_id and Path(main_condition['data_root']).resolve(strict=True) == data,
                    'main_condition_data_root_disagrees')
            ticket_path = getattr(args, 'capacity_reservation', None)
            require(ticket_path is not None, 'main_condition_requires_quantity_reservation')
            ticket_path = ticket_path.resolve(strict=True)
            require(ticket_path.is_relative_to(data/'Reservations'/'MainDisk') and not ticket_path.is_symlink() and
                    not ticket_path.is_junction(), 'main_capacity_ticket_path')
            ticket = json.loads(ticket_path.read_bytes()); policy = main_condition['capacity_policy']
            registry = Path(policy['registry_directory']).resolve(strict=True)
            require(registry == Path(ticket['registry_directory']).resolve(strict=True) and
                    registry.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')),
                    'main_capacity_registry_binding')
            require(capacity_record(registry/'capability.json') == policy['capability_record'], 'main_capacity_capability_binding')
            pool = DiskCapacity(registry)
            require(Path(pool.capability['disk_root']).resolve(strict=True) == data and
                    pool.capability['volume_serial'] == marker['volume_serial'], 'main_capacity_wrong_data_volume')
            capacity = pool.admit(ticket_path, case_id=main_condition['id'], root_commit=args.expected_root_commit,
                                  storage_id=args.archive_id, minimum_bytes=limits['maximum_primary_bytes']+1024**3)
            write_new(output/'capacity-admission.json', capacity)
            external_inputs = list(main_condition['external_data_inputs'])
            external_inputs.append(dict(name='main_capacity_ticket', path=str(ticket_path), **capacity_record(ticket_path)))
            if recipe.get('protocol_id')=='P4-main-axone-training-v3':
                from Scripts.StructTrain.AxoneTimeLearner import main_canonical_phase as phase
                require(any(r['workspace_path']==phase.NAME for r in recipe['source_records']),'main_phase_verifier_not_declared')
                adapter=phase.h.load('main_gate_phase_seal',source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
                admitted=phase.require_phase(source,args.expected_root_commit,data,main_condition['id'],phase_path,adapter)
                if admitted is not None:
                    write_new(output/'canonical-phase-admission.json',admitted)
                    external_inputs+=admitted['external_inputs']
            if recipe.get('kind')=='axone_trained_arbor_transfer_contract':
                from Scripts.StructTrain.AxoneTimeLearner import arbor_transfer_runtime as transfer
                transfer_seal=transfer.h.load('arbor_transfer_native_admission_archive',source/
                    'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
                transfer.recheck(source,source,args.expected_root_commit,data,main_condition,transfer_seal)
            if recipe.get('kind') == P7_KIND:
                from Scripts.StructTrain.AxoneTimeLearner import robustness_native_contract as p7_contract
                p7_seal = p7_contract.h.load('P7_gate_parent_archive', source/
                    'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
                p7_parent_admission = p7_contract.recheck(source, data, recipe, main_condition, args.case_id, p7_seal)
                from Scripts.StructTrain.AxoneTimeLearner import robustness_primary_claim as p7_claim
                claimed = getattr(args, 'p7_primary_claim', None)
                require(claimed is not None, 'P7_permanent_primary_claim_required')
                expected_claim = p7_claim.existing(p7_claim.REGISTRY, main_condition,
                    p7_claim.from_source(source, main_condition), args.expected_root_commit, output.name)
                require(claimed.resolve(strict=True) == expected_claim, 'P7_wrong_primary_claim_path')
                external_inputs.append(dict(name='P7_primary_claim', path=str(expected_claim), **capacity_record(expected_claim)))
                external_inputs = p7_contract.merge_external_inputs(external_inputs, p7_parent_admission['external_data_inputs'])
                write_new(output/'P7-parent-admission-before.json', p7_parent_admission)
            if recipe.get('kind') == P7_CONTROL_KIND:
                from Scripts.StructTrain.AxoneTimeLearner import robustness_window_control as p7_control
                p7_seal = p7_control.b.h.load('P7_control_parent_archive', source/
                    'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
                p7_parent_admission = p7_control.recheck(source, data, recipe, main_condition, args.case_id, p7_seal)
                external_inputs = p7_control.native.merge_external_inputs(external_inputs, p7_parent_admission['external_data_inputs'])
                write_new(output/'P7-parent-admission-before.json', p7_parent_admission)
            if recipe.get('kind')=='axone_trained_arbor_growth_contract':
                from Scripts.StructTrain.AxoneTimeLearner import arbor_growth_runtime as growth
                growth_seal=growth.h.load('arbor_growth_native_parent_archive',source/
                    'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
                growth_actual=growth.recheck(source,source,args.expected_root_commit,data,main_condition,growth_seal)
            write_new(output/'main-condition.json', main_condition)
        if recipe.get('kind') in ('axone_all_spans_local_m4_initialization_contract',
                                  'axone_all_spans_local_m4_span_training_contract'):
            require(main_condition is None, 'p5_span_gate_cannot_use_main_condition_selector')
            from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard, validate_limits
            from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity, record as capacity_record
            from Scripts.StructTrain.TimeLearner.native_gate_inputs import valid_windows_declarations
            study_limits = recipe['execution_limits']; validate_limits(study_limits)
            require(args.wall_seconds == study_limits['maximum_wall_seconds'] and
                    args.memory_bytes == study_limits['maximum_memory_bytes'], 'p5_span_process_limits_disagree')
            external_inputs = list(recipe['external_data_inputs'])
            require(valid_windows_declarations(external_inputs) and len(external_inputs) == 4 and
                    {r['name'] for r in external_inputs} == {'archive_marker', 'receiver_archive',
                        'cold_analysis_pointer', 'cold_native_pointer'} and
                    all(Path(r['path']).resolve(strict=True).is_relative_to(data) for r in external_inputs),
                    'p5_span_external_inputs_not_declared')
            ticket_path = getattr(args, 'study_capacity_reservation', None)
            require(ticket_path is not None, 'p5_span_requires_quantity_reservation')
            ticket_path = ticket_path.resolve(strict=True)
            require(ticket_path.is_relative_to(data/'Reservations'/'MainDisk') and not ticket_path.is_symlink() and
                    not ticket_path.is_junction(), 'p5_span_capacity_ticket_path')
            policy = recipe['capacity_policy']; registry = Path(policy['registry_directory']).resolve(strict=True)
            require(registry.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and
                    capacity_record(registry/'capability.json') == policy['capability_record'], 'p5_span_capacity_policy_changed')
            pool = DiskCapacity(registry)
            require(Path(pool.capability['disk_root']).resolve(strict=True) == data and
                    pool.capability['volume_serial'] == marker['volume_serial'], 'p5_span_capacity_wrong_volume')
            capacity = pool.admit(ticket_path, case_id=recipe['capacity_case_id'], root_commit=args.expected_root_commit,
                storage_id=args.archive_id, minimum_bytes=study_limits['maximum_primary_bytes']+1024**3)
            write_new(output/'capacity-admission.json', capacity)
            external_inputs.append(dict(name='p5_span_capacity_ticket', path=str(ticket_path), **capacity_record(ticket_path)))
        if recipe.get('protocol_id')=='P5-local-m4-observer-control-v3':
            from Scripts.StructTrain.AxoneTimeLearner.native_group_control_gate import admit_control
            from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
            control_admission = admit_control(recipe,args,data,marker)
            study_limits = control_admission['limits']; external_inputs = control_admission['external_data_inputs']
            write_new(output/'capacity-admission.json',control_admission['capacity_admission'])
        if recipe.get('kind')=='axone_main_physical_recovery_contract':
            from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
            auxiliary=recipe.get('auxiliary_gate_producer')
            if producer != source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py':
                require(type(auxiliary) is dict and auxiliary.get('workspace_path')=='Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'
                    and re.fullmatch('[0-9a-f]{40}',auxiliary.get('root_commit','')) is not None
                    and producer.stat().st_size==auxiliary.get('bytes') and sha(producer)==auxiliary.get('sha256'),
                    'physical_recovery_unregistered_auxiliary_gate')
                original=subprocess.check_output(['git','-C',str(source),'show',auxiliary['root_commit']+':'+auxiliary['workspace_path']],
                    creationflags=subprocess.CREATE_NO_WINDOW)
                require(original==producer.read_bytes(),'physical_recovery_auxiliary_not_published_git_bytes')
            from Scripts.StructTrain.AxoneTimeLearner.main_physical_recovery import admit
            recovery_admission=admit(recipe,args,data,marker,source)
            study_limits=recovery_admission['limits'];external_inputs=recovery_admission['external_data_inputs']
            write_new(output/'capacity-admission.json',recovery_admission['capacity_admission'])
        closure = source_closure(source)
        before = inventory(runtime)
        require(before and "Test_PulseLib_StorageComponents.exe" in before and
                "NeuroModelerConsole.ini" in before, "native_runtime_incomplete")
        compiler, compiler_info = compiler_record(cache, file_record)
        backend_record = file_record(Path(backend.__file__))
        flags = build_flags(cache)
        compiled_origin_flags = dict(flags)
        flags.update({"role": "axon_engineering_native_gate",
                      "windows_backend_sha256": backend_record["sha256"],
                      "resolved_compiler_info_sha256": compiler_info["sha256"],
                      "axon_supervisor_sha256": producer_before["sha256"]})
        if cohort_admission is not None:
            flags.update(cohort_contract.semantic_flags(cohort_admission))
        manifest = {
            "schema_version": 2, "windows_source_root": str(source), "source_closure": closure,
            "executable": file_record(runtime / "Test_PulseLib_StorageComponents.exe"),
            "app_ini": file_record(runtime / "NeuroModelerConsole.ini"), "compiler": compiler,
            "build_flags": flags,
            "resolved_libraries": [file_record(runtime / relative) for relative in before
                                   if relative.lower().endswith(".dll")],
            "loaded_process_files": None, "windows_backend": backend_record,
            "loader_environment": {name: os.environ.get(name) for name in
                                   ("PATH", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM")},
        }
        if supervision is not None:
            manifest.update(compiled_origin_build_flags=compiled_origin_flags,
                auxiliary_supervision=supervision.registration)
        if cohort_admission is not None:
            manifest['auxiliary_cohort_gate'] = cohort_admission
        manifest["runtime_identity"] = runtime_content_identity(manifest)
        manifest["runtime_fingerprint"] = digest_json(manifest["runtime_identity"])
        write_new(output / "runtime.json", manifest)
        write_new(output / "runtime-files-before.json", before)
        write_new(output / "producer.json", producer_before)
        write_new(output / "resolved-compiler.json", {"compiler": compiler, "cmake_info": compiler_info,
                  "cache": file_record(cache)})
        write_new(output / "source-protocol.json", recipe)
        write_new(output / "source-protocol-record.json", protocol_before)
        specification = {
            "kind": "timelearner_native_test_gate", "schema_version": 7,
            "runtime_manifest": str(output / "runtime.json"), "source_root": str(source),
            "expected_test_ids": expected, "maximum_wall_seconds": args.wall_seconds,
            "asan_options": "", "cooperative_runtime_capture": True,
            "process_limits": {"memory_bytes": args.memory_bytes, "maximum_processes": 8},
            "worker_lock": str(data / "Locks" / "native-worker.lock"), "artifact_directories": {},
        }
        if main_condition is not None:
            specification.update(schema_version=8, data_inputs=external_inputs)
            output_guard = OutputBudgetGuard(output, output/'resource-cancel.json', main_condition['execution_limits'])
            write_new(output/'resource-preflight.json', output_guard.preflight())
        elif study_limits is not None:
            specification.update(schema_version=8, data_inputs=external_inputs)
            output_guard = OutputBudgetGuard(output, output/'resource-cancel.json', study_limits)
            write_new(output/'resource-preflight.json', output_guard.preflight())
        group_ticket = getattr(args,'native_group_ticket',None)
        require(recipe.get('kind') != 'axone_shared_m4_runtime_contract' or group_ticket is not None,
                'shared_m4_private_group_slot_required')
        group_admission = None
        if group_ticket is not None:
            group_ticket = group_ticket.resolve(strict=True)
            group_arguments = dict(source_root=source,source_root_commit=args.expected_root_commit,
                data_root=data,archive_id=args.archive_id,runtime=runtime,protocol=protocol,
                selected_test_id=expected[0],output=output,memory_bytes=args.memory_bytes,wall_seconds=args.wall_seconds)
            require(len(expected) == 1, 'native_group_one_declared_native_case_required')
            if recipe.get('kind') == 'axone_shared_m4_runtime_contract':
                import importlib.util
                sys.path.insert(0,str(producer.parent))
                spec = importlib.util.spec_from_file_location('shared_m4_gate_group',producer.with_name('shared_m4_group_admission.py'))
                shared_group = importlib.util.module_from_spec(spec);spec.loader.exec_module(shared_group)
                admit_group = shared_group.admit
            elif main_condition is not None and recipe.get('kind')=='axone_main_training_contract':
                from Scripts.StructTrain.AxoneTimeLearner.main_group_admission import admit as admit_group
                require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/main_group_admission.py'
                            for r in recipe['source_records']), 'main_group_verifier_not_declared')
                group_arguments.update(main_condition=condition_path,canonical_phase=phase_path)
                if getattr(args,'prestart_recovery_plan',None) is not None:
                    require(supervision is not None,'prestart_recovery_requires_registered_supervision')
                    from prestart_group_admission import admit as admit_group
                    group_arguments.update(prestart_plan=args.prestart_recovery_plan,
                        prestart_bin_commit=args.prestart_recovery_bin_commit)
            elif main_condition is not None and recipe.get('kind')=='axone_main_evaluation_contract':
                from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_group_admission import admit as admit_group
                require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/main_evaluation_group_admission.py'
                            for r in recipe['source_records']),'main_eval_group_verifier_not_declared')
                require(phase_path is None,'main_eval_group_cannot_borrow_canonical_training_phase')
                group_arguments.update(main_condition=condition_path)
            elif main_condition is not None and recipe.get('kind')=='axone_conduction_operating_envelope_runtime_contract':
                from Scripts.StructTrain.AxoneTimeLearner.conduction_group_admission import admit as admit_group
                require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/conduction_group_admission.py'
                            for r in recipe['source_records']),'conduction_group_verifier_not_declared')
                group_arguments.update(main_condition=condition_path)
            elif main_condition is not None and recipe.get('kind')=='axone_all_spans_local_m4_evaluation_contract':
                from Scripts.StructTrain.AxoneTimeLearner.local_evaluation_group_admission import admit as admit_group
                require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/local_evaluation_group_admission.py'
                            for r in recipe['source_records']), 'local_group_verifier_not_declared')
                require(phase_path is None, 'local_group_cannot_borrow_canonical_training_phase')
                group_arguments.update(main_condition=condition_path)
            elif main_condition is not None and recipe.get('kind') == P7_CONTROL_KIND:
                from Scripts.StructTrain.AxoneTimeLearner.robustness_window_control import admit_group
            elif main_condition is not None and recipe.get('kind') == P7_KIND:
                from Scripts.StructTrain.AxoneTimeLearner.robustness_group_admission import admit as admit_group
                require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/robustness_group_admission.py'
                            for r in recipe['source_records']), 'P7_group_verifier_not_declared')
                group_arguments.update(main_condition=condition_path)
            else:
                require(main_condition is None and recipe.get('protocol_id')=='P5-local-m4-observer-control-v3',
                        'native_group_protocol_not_admitted')
                from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import admit as admit_group
            group_admission = admit_group(group_ticket,**group_arguments)
            write_new(output/'native-group-admission-before.json',group_admission)
            specification.update(schema_version=8,worker_lock=group_admission['slot_lock'],
                data_inputs=external_inputs+group_admission['external_data_inputs'])
        bundle = None
        if len(specification.get('data_inputs', [])) > 8:
            from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as bundled
            require(any(r['workspace_path']=='Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py'
                        for r in recipe.get('source_records',[])), 'native_input_bundle_helper_not_declared')
            bundle_rows = specification['data_inputs']
            bundle = output/'external-inputs.bundle.json'
            specification['data_inputs'] = [bundled.create(bundle_rows, bundle)]
            bundle_before = bundled.verify(bundle, expected_rows=bundle_rows)
            write_new(output/'input-bundle-before.json', bundle_before)
        if recipe.get('kind')=='axone_trained_arbor_growth_contract':
            growth_dispatch_name='Scripts/StructTrain/AxoneTimeLearner/run_arbor_growth_case.py'
            require(any(r['workspace_path']==growth_dispatch_name for r in recipe['source_records']),
                    'growth_dispatch_verifier_not_declared')
            growth_dispatch=growth.h.load('growth_primary_native_admission',source/growth_dispatch_name)
            growth_dispatch.admit_native(main_condition,growth_actual['parents'],args.expected_root_commit,output)
        write_new(output / "gate-specification.json", specification)
        if recipe.get('kind') == 'axone_shared_m4_runtime_contract':
            claim = cohort_contract.consume_primary(recipe, cohort_admission['condition_id'], output)
            write_new(output / 'shared-m4-primary-claim.json', claim)
        if output_guard is None:
            gate = run_native_gate(output / "gate-specification.json", output / "native-gate")
        else:
            gate = run_native_gate(output / "gate-specification.json", output / "native-gate",
                                   monitor=output_guard, cancel_file=output_guard.cancel)
        if group_admission is not None:
            checked_group = admit_group(group_ticket,**group_arguments)
            require(checked_group == group_admission,'native_group_admission_changed_during_execution')
            write_new(output/'native-group-admission-after.json',checked_group)
        if recipe.get('kind')=='axone_main_physical_recovery_contract':
            admit(recipe,args,data,marker,source)
            write_new(output/'physical-recovery-inputs-after.json',{'all_original_inputs_rechecked':True,
                'original_training_claims_retained':True,'new_training_authorized':False})
        if bundle is not None:
            bundle_after = bundled.verify(bundle, expected_rows=bundle_rows)
            require(bundle_after == bundle_before, 'native_input_bundle_changed_during_execution')
            write_new(output/'input-bundle-after.json', bundle_after)
        if p7_parent_admission is not None:
            p7_check = p7_control.recheck if recipe.get('kind') == P7_CONTROL_KIND else p7_contract.recheck
            p7_after = p7_check(source, data, recipe, main_condition, args.case_id, p7_seal)
            require(p7_after == p7_parent_admission, 'P7_parent_changed_during_execution')
            write_new(output/'P7-parent-admission-after.json', p7_after)
        after = inventory(runtime)
        write_new(output / "runtime-files-after.json", after)
        require(after == before and source_closure(source) == closure, "native_runtime_or_source_changed")
        require(sha(producer) == producer_before["sha256"], "native_gate_producer_changed")
        require(file_record(protocol) == protocol_before, "protocol_changed")
        require(not git("status", "--porcelain", "--untracked-files=all"), "native_gate_changed_sdk_files")
        if supervision is not None:
            supervision.recheck()
            write_new(output/'registered-supervision-admission-after.json',supervision.registration)
        if cohort_admission is not None:
            cohort_after = cohort_contract.admit_runtime(recipe,source,producer,**cohort_arguments)
            require(cohort_after == cohort_admission,'cohort_foundations_admission_changed')
            write_new(output/'cohort-foundations-admission-after.json',cohort_after)
        result.update(complete=True, expected_cases=len(expected), gate=gate,
                      runtime_fingerprint=manifest["runtime_fingerprint"],
                      native_checks_passed=gate.get("validity") == "valid" and gate.get("assertion_status") == "passed")
    except BaseException as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    finally:
        if output_guard is not None:
            try:
                write_new(output/'resource-guard.json', output_guard.report())
            except Exception as error:
                result['resource_guard_report_error'] = str(error)
        write_new(output / "result.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-root", "runtime", "cache", "protocol", "data-root", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--archive-id", required=True)
    parser.add_argument("--expected-root-commit", required=True)
    parser.add_argument("--partition", choices=("lifecycle", "linear", "tree", "delay", "all"), default="all")
    parser.add_argument("--case-id", help="One exact test identity already present in the declared partition.")
    parser.add_argument("--wall-seconds", type=int, default=1800)
    parser.add_argument("--memory-bytes", type=int, default=2 * 1024**3)
    parser.add_argument("--main-condition", type=Path, help="Exact declared runnable main condition with external inputs and output guard.")
    parser.add_argument('--p7-primary-claim', type=Path, help='Permanent claim for this exact frozen-parent P7 batch and Native attempt.')
    parser.add_argument('--main-canonical-phase',type=Path,help='Sealed sixty-case canonical phase required for heterogeneous main AX training.')
    parser.add_argument("--capacity-reservation", type=Path, help="Immutable active disk-quantity reservation for the selected main case.")
    parser.add_argument("--study-capacity-reservation", type=Path, help="Immutable disk-quantity reservation for a declared P5 span batch or cold construction gate.")
    parser.add_argument('--native-group-ticket',type=Path,
        help='Live owned slot: M4 qualification, or separately admitted P4 with full ten-worker parity and binding.')
    parser.add_argument('--registered-supervision-profile',type=Path,
        help='Explicit qualified Python supervisor, separate from the unchanged compiled SDK.')
    parser.add_argument('--prestart-recovery-plan',type=Path)
    parser.add_argument('--prestart-recovery-bin-commit')
    args = parser.parse_args()
    require(re.fullmatch("[0-9a-f]{40}", args.expected_root_commit) is not None, "invalid_expected_source_commit")
    require((args.prestart_recovery_plan is None)==(args.prestart_recovery_bin_commit is None),
        'prestart_recovery_arguments_required_together')
    require(args.prestart_recovery_plan is None or (args.native_group_ticket is not None and
        args.registered_supervision_profile is not None and args.main_condition is not None),
        'prestart_recovery_requires_registered_guarded_native_group')
    require(1 <= args.wall_seconds <= 86400 and 32*1024**2 <= args.memory_bytes <= 64*1024**3,
            "invalid_native_gate_resource_limits")
    result = run(args)
    print(json.dumps({key: result.get(key) for key in
                      ("complete", "native_checks_passed", "expected_cases", "error")}, ensure_ascii=False))
    return 0 if result["native_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
