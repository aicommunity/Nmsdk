"""Seal a completed server .15 attempt in place and emit a compact archive pointer."""
from __future__ import annotations
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def write_new(path, document):
    payload = (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def record(path):
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns, before.st_ino) ==
            (after.st_size, after.st_mtime_ns, after.st_ino), "archive_file_changed_while_reading")
    return {"bytes": after.st_size, "sha256": digest.hexdigest()}


def private(path):
    absolute = path.absolute()
    for item in (absolute, *absolute.parents):
        require(not item.is_symlink() and not item.is_junction(), "archive_reparse_path")
    return absolute.resolve(strict=True)


def root_identity(root, archive_id):
    require(os.name == "nt" and socket.gethostname().upper() == "AQUA3060", "server15_required")
    root = private(root)
    marker_path = root/"archive.root.json"
    marker = read(marker_path)
    require(marker.get("kind") == "nmsdk_axone_timelearner_data_root" and marker.get("schema_version") == 1 and
            marker.get("archive_id") == archive_id and marker.get("computer") == "AQUA3060" and
            marker.get("file_system") == "NTFS" and root.anchor.upper() == "E:\\" and
            private(Path(marker["authoritative_root"])) == root, "archive_root_identity_mismatch")
    serial, maximum, flags = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
    filesystem = ctypes.create_unicode_buffer(64)
    query = ctypes.WinDLL("kernel32", use_last_error=True).GetVolumeInformationW
    query.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                      ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
                      wintypes.LPWSTR, wintypes.DWORD]
    query.restype = wintypes.BOOL
    if not query(root.anchor, None, 0, ctypes.byref(serial), ctypes.byref(maximum),
                 ctypes.byref(flags), filesystem, len(filesystem)):
        raise ctypes.WinError(ctypes.get_last_error())
    require(filesystem.value == "NTFS" and f"{serial.value:08X}" == marker.get("volume_serial"),
            "archive_volume_changed")
    return root, marker, record(marker_path)


def inventory(attempt, maximum_bytes, maximum_files):
    files, total = {}, 0
    for path in sorted(attempt.rglob("*")):
        require(not path.is_symlink() and not path.is_junction(), "attempt_reparse_point")
        if not path.is_file():
            continue
        require(total+path.stat().st_size <= maximum_bytes and len(files) < maximum_files,
                "archive_inventory_budget_exceeded")
        value = record(path)
        total += value["bytes"]
        require(total <= maximum_bytes, "archive_inventory_budget_exceeded")
        files[path.relative_to(attempt).as_posix()] = value
    require(bool(files), "empty_attempt")
    return files, total


def terminal(attempt, role):
    if role == 'analysis' and read(attempt/'result.json').get('kind') == 'axone_accounted_frozen_parent_catalog':
        import importlib.util
        spec=importlib.util.spec_from_file_location('accounted_catalog_archive',Path(__file__).with_name('accounted_parent_catalog.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.inventory(read(attempt/'result.json'))
        return dict(role='analysis',analysis_complete=True,process_closure='not_captured_for_auxiliary_analysis_process',
            all_parent_models_accounted=True,p6_full_numeric_completion=False,p7_matrix_admitted=False,scientific_verdict=None)
    if role == 'analysis' and read(attempt/'result.json').get('kind') == 'axone_completed_distributed_main_evaluation_matrix':
        import importlib.util
        spec=importlib.util.spec_from_file_location('distributed_completion_terminal',Path(__file__).with_name('distributed_main_completion.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        document=read(attempt/'result.json');module.inventory(document)
        return dict(role='analysis',analysis_complete=True,process_closure='not_captured_for_auxiliary_analysis_process',scientific_verdict=None)
    if role == "native":
        document = read(attempt/"result.json")
        if document.get('kind') == 'axone_P8_detached_leaf_D4_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('detached_leaf_D4_archive',Path(__file__).with_name('p8_leaf_replay_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_frozen480_Evaluation_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('standalone_frozen480_archive',Path(__file__).with_name('p8_frozen480_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_activity_case' and document.get('execution_node','AQUA3060') not in ('AQUA3060','MINIPC'):
            raise ValueError('unsupported_activity_execution_node')
        if document.get('kind') == 'axone_P8_activity_archive_probe' and document.get('execution_node','AQUA3060') != 'AQUA3060':
            raise ValueError('unsupported_activity_probe_node')
        if document.get('kind') == 'axone_P8_activity_case' and document.get('execution_node') == 'MINIPC':
            import importlib.util
            spec=importlib.util.spec_from_file_location('MINIPC_activity_P8_archive',Path(__file__).with_name('p8_activity_peer_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') in ('axone_P8_activity_case','axone_P8_activity_archive_probe'):
            import importlib.util
            spec=importlib.util.spec_from_file_location('activity_P8_case_archive',Path(__file__).with_name('p8_activity_case_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_rewired_R2_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('rewired_P8_case_archive',Path(__file__).with_name('p8_rewired_case_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_passive_conduction_D1_negative_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('negative_D1_conduction_archive',Path(__file__).with_name('p8_conduction_negative_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_passive_conduction_D1_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('passive_D1_conduction_archive',Path(__file__).with_name('p8_conduction_diagnostic_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_fixed_header_numerical_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('fixed_header_P8_numerical_archive',Path(__file__).with_name('p8_fixed_numerical_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_frozen_Evaluation_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('frozen_p8_Evaluation_archive_contract',Path(__file__).with_name('p8_frozen_evaluation_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_P8_local_cohort_case':
            import importlib.util
            spec=importlib.util.spec_from_file_location('cohort_p8_case_archive_contract',Path(__file__).with_name('p8_cohort_case_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        document = read(attempt/"result.json")
        if document.get('kind') == 'axone_windows_peer_cohost_p8_local_traincal_native_gate':
            import importlib.util
            spec=importlib.util.spec_from_file_location('peer_local_p8_traincal_archive_contract',Path(__file__).with_name('p8_peer_local_traincal_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_windows_cohost_p8_traincal_native_gate':
            import importlib.util
            spec=importlib.util.spec_from_file_location('cohost_p8_traincal_archive_contract',Path(__file__).with_name('p8_cohost_traincal200_archive.py'))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        if document.get('kind') == 'axone_windows_peer_p8_traincal_native_gate':
            import importlib.util
            scope=document.get('execution_scope')
            contracts={
                'P8_first_private_span50_TrainCal':'p8_peer_traincal_archive.py',
                'P8_first_private_span100_TrainCal':'p8_peer_traincal100_archive.py',
                'P8_first_private_span480_TrainCal_MINIPC':'p8_minipc_traincal480_archive.py',
            }
            if scope not in contracts:raise ValueError('unsupported_peer_TrainCal_archive_scope')
            contract_name=contracts[scope]
            spec=importlib.util.spec_from_file_location('peer_p8_traincal_archive_contract',Path(__file__).with_name(contract_name))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        peer_p8_control = document.get('kind') == 'axone_windows_peer_p8_numerical_control_native_gate'
        if peer_p8_control:
            import importlib.util
            contract_name = ('p8_minipc_numerical_archive.py'
                if document.get('execution_node') == 'MINIPC' else 'p8_peer_numerical_archive.py')
            spec=importlib.util.spec_from_file_location('peer_p8_numerical_archive_contract',Path(__file__).with_name(contract_name))
            contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
            return contract.terminal(attempt)
        delegated = document.get("kind") == "axone_cpp_metadata_native_gate"
        node_control = document.get("kind") == "axone_windows_node_control_native_gate"
        node_conduction = document.get('kind') == 'axone_windows_node_conduction_native_gate'
        node_startup = document.get('kind') == 'axone_windows_portable_startup17_native_gate'
        node_readiness = document.get('kind') == 'axone_windows_portable_readiness21_native_gate'
        require(document.get("kind") == "axone_server15_native_gate" or delegated or node_control or node_conduction or node_startup or node_readiness,
                "unsupported_native_gate_kind")
        if node_startup or node_readiness:
            import importlib.util
            module_name='portable_readiness21_native' if node_readiness else 'portable_startup17_native'
            spec=importlib.util.spec_from_file_location(module_name+'_archive_contract',Path(__file__).with_name(module_name+'.py'))
            portable=importlib.util.module_from_spec(spec);spec.loader.exec_module(portable)
            portable.terminal(document)
            require(record(attempt/'first-native-claim.json')==document.get('first_native_claim_record'),'portable_native_claim_bytes_changed')
            portable.claim(read(attempt/'first-native-claim.json'))
        if delegated:
            require(document.get("execution_scope") == "cpp_metadata_only" and document.get("models_executed") is False and
                    document.get("execution_node") in ("AQUA3060", "MINIPC", "RYZEN7-5825U") and
                    document.get("expected_cases") == 17 and document.get("selected_test_id") is None,
                    "delegated_metadata_scope_changed")
        if node_control:
            require(document.get('execution_scope') in ('windows_node_serial_m4_v1','windows_node_parallel_m4_v1') and
                    document.get('models_requested') is True and document.get('models_executed') in (True,False,None) and
                    document.get('scientific_matrix_executed') is False and
                    document.get('execution_node') in ('MINIPC','RYZEN7-5825U') and document.get('expected_cases')==1 and
                    document.get('selected_test_id')=='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen',
                    'node_control_native_scope_changed')
        if node_conduction:
            require(document.get('execution_scope')=='windows_node_p1_envelope_v1' and
                document.get('compiled_root_commit')=='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77' and
                document.get('execution_node') in ('MINIPC','RYZEN7-5825U') and
                document.get('models_requested') is True and document.get('models_executed') in (True,False,None) and
                document.get('learning_performed') is False and document.get('classification_evaluated') is False and
                document.get('expected_cases')==1 and type(document.get('selected_test_id')) is str and
                document['selected_test_id']=='P1OperatingEnvelope/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/'+document['case_id'],
                'node_conduction_native_scope_changed')
        require(
                (document.get("complete") is True or bool(document.get("error"))),
                "native_attempt_not_terminal")
        process = attempt/"native-gate/process"
        closure = "not_started"
        process_evidence = {"execution": "not_started", "validity": "not_assessed",
                            "runtime_provenance": "not_started", "cooperative_capture": "not_started"}
        if process.exists():
            owned = read(process/"result.json")
            require(owned.get("kind") == "timelearner_windows_process_result" and
                    owned.get("all_processes_closed") is True, "owned_native_processes_not_closed")
            closure = "bound_windows_job_closed"
            process_evidence = {name: owned.get(name) for name in
                                ("execution", "validity", "runtime_provenance", "cooperative_capture")}
        if (node_startup or node_readiness) and document['native_checks_passed']:
            require(closure=='bound_windows_job_closed' and process_evidence==dict(execution='completed',validity='valid',
                runtime_provenance='loaded_files_captured',cooperative_capture='completed'),'portable_native_actual_process_required')
            specification=read(attempt/'native-gate/specification.json')
            require(specification.get('expected_test_ids')==list(portable.TESTS) and specification.get('maximum_wall_seconds')==portable.WALL and
                specification.get('process_limits')==dict(memory_bytes=portable.MEMORY,maximum_processes=8) and
                specification.get('cooperative_runtime_capture') is True and specification.get('schema_version')==7,
                'portable_native_exact_native_specification_required')
        status = {"role": role, "process_closure": closure, "process_evidence": process_evidence,
                "complete": document.get("complete"),
                "validity": document.get("gate", {}).get("validity"),
                "assertion_status": document.get("gate", {}).get("assertion_status"),
                "native_checks_passed": document.get("native_checks_passed"),
                "scientific_verdict": None}
        if delegated:
            status.update(execution_node=document["execution_node"],execution_scope="cpp_metadata_only",models_executed=False)
        if node_control:
            status.update(execution_node=document['execution_node'],execution_scope=document['execution_scope'],
                          models_requested=True,models_executed=document['models_executed'],scientific_matrix_executed=False)
        if node_conduction:
            status.update(execution_node=document['execution_node'],execution_scope=document['execution_scope'],
                models_requested=True,models_executed=document['models_executed'],learning_performed=False,classification_evaluated=False)
        if node_startup or node_readiness:
            status.update(execution_node=document['execution_node'],execution_scope=document['execution_scope'],
                models_requested=True,models_executed=document['models_executed'],scientific_matrix_executed=False,classification_evaluated=False)
        return status
    if role == "analysis":
        document = read(attempt/"result.json")
        require(document.get("kind") in ("axone_feedback_first_reference_independent_reading", "axone_dendritic_policy_analysis", "axone_foundation_integration_analysis", "axone_source_binding_integration_analysis", "axone_binding_identity_analysis", "axone_factory_diagnostic_analysis", "axone_p1_sparse_baseline_analysis",
                                        "axone_main_case_pipeline", "axone_main_matrix_dispatch",
                                        "axone_capture_failed_training_payload_analysis",
                                        "axone_main_evaluation_pipeline", "axone_main_evaluation_native_group_execution",
                                        "axone_windows_node_group_control_execution", "axone_windows_node_group_control_analysis",
                                        "axone_node_conduction_group_execution", "axone_node_conduction_analysis",
                                        "axone_node_conduction_matrix_analysis",
                                        "axone_capture_backend_group_execution",
                                        "axone_capture_backend_group_analysis",
                                        "axone_node_conduction_retained_failure_analysis",
                                        "axone_main_analysis_quantity_qualification", "axone_main_pipeline_source_preparation",
                                        "axone_main_native_group_execution",
                                        "axone_main_group_matrix_dispatch",
                                        "axone_local_evaluation_native_group_execution",
                                        "axone_local_evaluation_group_matrix_dispatch",
                                        "axone_interrupted_p6_calibration_analysis",
                                        "axone_interrupted_p4_training_readback",
                                        "axone_main_physical_recovery_source_preparation",
                                        "axone_main_physical_recovery_analysis",
                                        "axone_archive_lineage_qt_probe",
                                        "axone_compiled_training_lineage_probe",
                                        "axone_regeneration_diagnostic_analysis",
                                        "axone_calibrated_delay_input_generation",
                                        "axone_conduction_matrix_analysis", "axone_conduction_figures",
                                        "axone_recovery_matrix_analysis", "axone_ideal_receiver_analysis",
                                        "axone_profile_selection", "axone_recovery_followup_analysis", "axone_receiver_figures",
                                        "axone_receiver_edit_analysis", "axone_probe_evidence_checks", "axone_external_probe_analysis",
                                        "axone_managed_training_analysis", "axone_external_probe_figures",
                                        "axone_managed_training_figures", "axone_managed_m4_pilot_analysis",
                                        "axone_numerical_refinement_analysis", "axone_uniform_node_profile_analysis",
                                        "axone_native_readout_analysis", "axone_managed_m4_pilot_figures",
                                        "axone_network_archive_analysis", "axone_local_training_analysis", "axone_main_training_analysis", "axone_main_evaluation_analysis",
                                        "axone_main_canonical_phase_analysis",
                                        "axone_arbor_archive_sandbox_analysis",
                                        "axone_arbor_archive_sandbox_figures",
                                        "axone_windows_owned_worker_qualification",
                                        "axone_windows_group_coordinator_qualification",
                                        "axone_coordinator_memory_qualification",
                                        "axone_interrupted_p6_prefix_preservation",
                                        "axone_lineage_evaluation_recovery_source_preparation",
                                        "axone_native_group_admission_qualification",
                                        "axone_native_group_control_execution",
                                        "axone_native_group_control_analysis",
                                        "axone_native_group_control_source_qualification",
                                        "axone_robustness_window_source_qualification",
                                        "axone_robustness_window_reader_source_qualification",
                                        "axone_robustness_batch_reader_source_qualification",
                                        "axone_robustness_parent_binding_source_qualification",
                                        "axone_robustness_native_contract_source_qualification",
                                        "axone_robustness_resource_projection_source_qualification",
                                        "axone_robustness_engineering_pipeline_source_qualification",
                                        "axone_robustness_engineering_pipeline",
                                        "axone_robustness_batch_analysis",
                                        "axone_robustness_window_control_case_analysis",
                                        "axone_robustness_control_execution",
                                        "axone_robustness_native_group_execution",
                                        "axone_robustness_native_group_pipeline",
                                        "axone_robustness_group_reader_recovery",
                                        "axone_robustness_group_matrix_slice",
                                        "axone_robustness_window_control_analysis",
                                        "axone_framed_artifact_interop_qualification",
                                        "axone_robustness_execution_source_preparation",
                                        "axone_arbor_attachment_source_preparation",
                                        "axone_trained_arbor_transfer_source_preparation",
                                        "axone_trained_arbor_transfer_analysis",
                                        "axone_trained_arbor_runtime_source_preparation",
                                        "axone_trained_arbor_transfer_dispatch",
                                        "axone_trained_arbor_dispatch_source_preparation",
                                        "axone_local_feedback_mechanism_analysis",
                                        "axone_local_feedback_mechanism_execution",
                                        "axone_conduction_operating_envelope_source_preparation",
                                        "axone_conduction_runtime_source_preparation",
                                        "axone_conduction_native_groups_source_preparation",
                                        "axone_conduction_native_group_execution",
                                        "axone_conduction_operating_envelope_analysis",
                                        "axone_conduction_matrix_source_preparation",
                                        "axone_conduction_independent_reader_dispatch",
                                        "axone_conduction_matrix_dispatch",
                                        "axone_trained_arbor_growth_binding",
                                        "axone_trained_arbor_growth_analysis",
                                        "axone_trained_arbor_growth_dispatch",
                                        "axone_trained_arbor_growth_matrix_slice",
                                        "axone_learned_readout_analysis", "axone_local_training_figures",
                                        "axone_p5_synthesis_preparation", "axone_p5_synthesis_figures",
                                        "axone_threshold_calibration_analysis", "axone_threshold_calibration_figures",
                                        "axone_native_probe_cost_analysis", "axone_archive_comparison_trace_diagnostic",
                                        "axone_unified_validation_summary", "axone_native_probe_cost_figures",
                                        "axone_passive_network_figures", "axone_auxiliary_probe_cost_analysis",
                                        "axone_auxiliary_calculation_logging_analysis", "axone_common_input_corpus_analysis",
                                        "axone_receiver_kernel_analysis", "axone_receiver_kernel_figures",
                                        "axone_canonical_study_analysis", "axone_canonical_study_figures",
                                        "axone_canonical_target_clock_analysis", "axone_canonical_metadata_replay_analysis",
                                        "axone_typed_source_guard_analysis", "passive_dendritic_transfer_analysis",
                                        "passive_dendritic_transfer_figures",
                                        "axone_local_m4_training_analysis", "axone_local_m4_initialization_analysis", "axone_local_m4_shared_reader_analysis",
                                        "axone_all_spans_local_m4_training_analysis", "axone_all_spans_local_m4_initialization_analysis",
                                        "axone_all_spans_local_m4_training_summary",
                                        "axone_local_feedback_m4_control_analysis",
                                        "axone_long_stream_readout_analysis", "axone_all_spans_robustness_source_preparation",
                                        "axone_all_spans_local_m4_evaluation_analysis", "axone_all_spans_local_m4_evaluation_source_preparation",
                                        "axone_all_spans_local_m4_evaluation_summary",
                                        "axone_all_span_local_evaluation_pipeline", "axone_local_evaluation_pipeline_source_preparation",
                                        "axone_all_span_local_evaluation_matrix", "axone_local_evaluation_matrix_source_preparation",
                                        "axone_local_m4_evaluation_analysis", "axone_local_m4_evaluation_preparation",
                                        "axone_local_m4_evaluation_reader_analysis") and
                type(document.get("analysis_complete")) is bool, "analysis_not_terminal")
        return {"role": role, "analysis_complete": document["analysis_complete"],
                "process_closure": "not_captured_for_auxiliary_analysis_process",
                "scientific_verdict": None}
    if role == "build":
        document = read(attempt/"build-result.json")
        require(document.get("kind") == "axone_server15_build_result" and
                (document.get("completed") is True or bool(document.get("error"))),
                "build_entrypoint_not_terminal")
        return {"role": role, "entrypoint_completed": document["completed"],
                "configure_exit": document.get("configure_exit"), "build_exit": document.get("build_exit"),
                "deployment_exit": document.get("deployment_exit"),
                "process_closure": "not_captured_by_native_job_backend", "scientific_verdict": None}
    document = read(attempt/"initialization.json")
    require(document.get("completed") is True or bool(document.get("error")), "setup_entrypoint_not_terminal")
    return {"role": role, "entrypoint_completed": document["completed"],
            "process_closure": "not_captured_by_native_job_backend", "scientific_verdict": None}


def seal(args):
    root, marker, marker_record = root_identity(args.data_root, args.archive_id)
    attempt = private(args.attempt)
    require(attempt.is_dir() and attempt.is_relative_to(root) and attempt != root and
            attempt.relative_to(root).parts[0] in ("Setup", "Builds", "NativeChecks", "Experiments"),
            "unsupported_external_attempt_scope")
    destination = root/"Seals"/args.seal_id
    require(not destination.exists(), "archive_seal_already_exists")
    status = terminal(attempt, args.role)
    files, total = inventory(attempt, args.maximum_bytes, args.maximum_files)
    destination.mkdir(parents=True, exist_ok=False)
    producer = Path(__file__).resolve(strict=True)
    manifest = {"kind": "axone_server15_attempt_manifest", "schema_version": 1,
                "archive_id": args.archive_id, "volume_serial": marker["volume_serial"],
                "attempt_relative": attempt.relative_to(root).as_posix(), "status": status,
                "files": files, "file_count": len(files), "total_bytes": total,
                "producer": {"path": str(producer), **record(producer)},
                "marker": marker_record, "created_utc": datetime.now(timezone.utc).isoformat()}
    write_new(destination/"manifest.json", manifest)
    second, second_total = inventory(attempt, args.maximum_bytes, args.maximum_files)
    require(second == files and second_total == total and terminal(attempt, args.role) == status,
            "attempt_changed_before_seal")
    root_after, marker_after, marker_record_after = root_identity(args.data_root, args.archive_id)
    require(root_after == root and marker_after == marker and marker_record_after == marker_record,
            "archive_root_changed_before_seal")
    pointer = {"kind": "axone_server15_archive_pointer", "schema_version": 1,
               "archive_id": args.archive_id, "computer": marker["computer"],
               "authoritative_root": str(root), "volume_serial": marker["volume_serial"],
               "attempt_relative": manifest["attempt_relative"],
               "manifest_relative": (destination/"manifest.json").relative_to(root).as_posix(),
               "manifest": record(destination/"manifest.json"), "file_count": len(files), "total_bytes": total,
               "integrity": "two_equal_full_inventories", "status": status, "scientific_verdict": None}
    write_new(destination/"pointer.archive.json", pointer)
    print(json.dumps({"pointer": str(destination/"pointer.archive.json"),
                      "file_count": len(files), "total_bytes": total, "status": status}, ensure_ascii=False))


def verify(args):
    root, marker, marker_record = root_identity(args.data_root, args.archive_id)
    pointer = read(private(args.verify_pointer))
    require(pointer.get("kind") == "axone_server15_archive_pointer" and pointer.get("schema_version") == 1 and
            pointer.get("archive_id") == args.archive_id and pointer.get("volume_serial") == marker["volume_serial"] and
            Path(pointer["authoritative_root"]).resolve(strict=True) == root, "archive_pointer_identity_mismatch")
    def member(relative):
        value = Path(relative)
        require(not value.is_absolute() and not value.drive and not value.root and ".." not in value.parts, "archive_member_escape")
        result = private(root/value)
        require(result.is_relative_to(root) and result != root, "archive_member_escape")
        return result
    manifest_path = member(pointer["manifest_relative"])
    require(record(manifest_path) == pointer["manifest"], "archive_manifest_hash_mismatch")
    manifest = read(manifest_path)
    require(manifest.get("kind") == "axone_server15_attempt_manifest" and manifest.get("schema_version") == 1 and
            manifest.get("archive_id") == args.archive_id and manifest.get("marker") == marker_record and
            manifest.get("attempt_relative") == pointer["attempt_relative"], "archive_manifest_identity_mismatch")
    attempt = member(pointer["attempt_relative"])
    actual, total = inventory(attempt, args.maximum_bytes, args.maximum_files)
    require(actual == manifest["files"] and len(actual) == manifest["file_count"] == pointer["file_count"] and
            total == manifest["total_bytes"] == pointer["total_bytes"] and
            terminal(attempt, pointer["status"]["role"]) == manifest["status"] == pointer["status"],
            "archive_attempt_changed")
    print(json.dumps({"verified": True, "file_count": len(actual), "total_bytes": total,
                      "scientific_verdict": None}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--attempt", type=Path)
    parser.add_argument("--verify-pointer", type=Path)
    parser.add_argument("--archive-id", required=True)
    parser.add_argument("--seal-id")
    parser.add_argument("--role", choices=("setup", "build", "native", "analysis"))
    parser.add_argument("--maximum-bytes", type=int, default=4*1024**3)
    parser.add_argument("--maximum-files", type=int, default=20000)
    args = parser.parse_args()
    require(args.maximum_bytes > 0 and args.maximum_files > 0, "invalid_archive_seal_limits")
    if args.verify_pointer is not None:
        require(args.attempt is None and args.role is None and args.seal_id is None, "mixed_archive_operations")
        verify(args)
    else:
        require(args.attempt is not None and args.role is not None and args.seal_id is not None and
                re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", args.seal_id), "incomplete_archive_seal_request")
        seal(args)


if __name__ == "__main__":
    main()
