"""Owned native Train/export/frozen evaluation, with portable primary evidence.

The Console validates and builds the effective native configuration. These
wrappers never synthesize a trained model. Stopped-state conversion requires
the explicit diagnostic-evaluate operation and retains diagnostic provenance.
Portable audits verify consistency; they do not attest arbitrary process records.
"""
from pathlib import Path, PurePosixPath
import hashlib
from contextlib import ExitStack

from .native_evidence import count, equal, load, number, require
from .model_identity import canonical_model_sha256 as sha
from .native_calibration_worker import _artifact_files, _digest, _evidence_boundary, _record, _signed, _write
from .process_runner import execute, verify_runtime
from .native_process_policy import validate_policy, execute_native, audit_contained_attempt
from .learned_evidence import load_case, audit_learned_state
from .recognition_evidence import audit_recognition_source
from .recognition_metrics import load_evaluation, score_recognition_evaluation
from .runtime import applied_loader_environment


TRAINING_FIELDS = {"owner_class", "implementation_id", "configuration", "profile_archives", "optional_modes",
                   "calculate_mode", "structure_build_mode", "maximum_model_ticks"}
FIELDS = {
    "train": TRAINING_FIELDS,
    "preflight": TRAINING_FIELDS,
    "export": {"implementation_id", "source_solo", "conversion_spec"},
    "evaluate": {"owner_class", "implementation_id", "source_recognition", "maximum_model_ticks", "run_id",
                 "coverage_policy", "criterion", "trials"},
}
FIELDS["probe"] = {"owner_class", "implementation_id", "model", "profile_archives", "stimulus_profile", "probe",
                   "maximum_model_ticks", "maximum_wall_seconds"}
FIELDS["diagnostic-evaluate"] = (FIELDS["evaluate"] - {"source_recognition"}) | {"source_stopped", "conversion_spec"}
FIELDS["physical-model-evaluate"] = (FIELDS["evaluate"] - {"source_recognition"}) | {"source_model_data"}
KINDS = {"preflight": "training", "train": "training", "export": "recognition_export", "evaluate": "evaluation", "diagnostic-evaluate": "diagnostic_evaluation"}
EXECUTION_KINDS = {"preflight": "preflight", "train": "training", "export": "conversion", "evaluate": "evaluation", "diagnostic-evaluate": "diagnostic_evaluation"}
KINDS["physical-model-evaluate"] = EXECUTION_KINDS["physical-model-evaluate"] = "physical_model_evaluation"
COMMON_EXECUTION = {"kind", "schema_version", "execution", "job_sha256", "model_revision", "model_ticks",
                    "artifacts", "evaluation_verdict", "sha256"}
EXECUTION_FIELDS = {
    "preflight": {"frequency_hz", "model_time_begin", "model_time_end", "training_started", "controller_state",
                  "reference_probes", "observed_probes", "integration"},
    "train": {"attempt_id", "package_path", "package_sha256", "training_outcome", "completed_boundary",
              "frequency_hz", "model_time_begin", "model_time_end"},
    "export": {"source_solo_sha256", "model_sha256"},
    "evaluate": {"run_id", "model_sha256", "observed_trials", "expected_trials", "frequency_hz",
                 "model_time_begin", "model_time_end"},
}

EXECUTION_FIELDS["diagnostic-evaluate"] = EXECUTION_FIELDS["evaluate"] | {
    "diagnostic_only", "source_stopped_sha256", "training_outcome", "training_reason"}
EXECUTION_FIELDS["physical-model-evaluate"] = EXECUTION_FIELDS["evaluate"] | {
    "data_only", "source_boundary", "training_certificate_transferred", "calibration_confirmed", "controller_checkpoint_restored"}


def _load_source_case(mode, path):
    if mode == "physical-model-evaluate":
        return (load(path),)
    if mode in ("diagnostic-evaluate", "probe"):
        from .stopped_evidence import load_case as load_stopped
        return load_stopped(path)
    return load_case(path)


def _audit_source(job, source_case, mode, *, proof_source=None):
    if mode == "physical-model-evaluate":
        from .physical_model_data_evidence import audit_physical_model_data
        require(job["source_model_data"] == source_case[0], "pipeline_physical_data_source_changed")
        audit_physical_model_data(source_case[0], frozen=True)
    elif mode == "export":
        require(job["source_solo"] == source_case[0], "pipeline_source_solo_changed")
        audit_learned_state(*source_case)
    elif mode == "diagnostic-evaluate":
        from .stopped_evidence import audit_stopped_state
        require(job["source_stopped"] == source_case[0], "pipeline_source_stopped_changed")
        audit_stopped_state(*source_case)
    elif mode == "evaluate":
        package = job["source_recognition"]
        if package.get("kind") == "timelearner_calibrated_recognition_state":
            from .calibrated_evidence import audit_calibrated_state
            audit_calibrated_state(package, source_case, proof_source=proof_source)
        else:
            audit_recognition_source(package, source_case)


@_evidence_boundary
def _validate_job(mode, job, source_case=None, *, historical_evaluation_reset=False, proof_source=None):
    require(type(historical_evaluation_reset) is bool and
            (not historical_evaluation_reset or mode in ('evaluate','diagnostic-evaluate','physical-model-evaluate')),
            'unsupported_pipeline_historical_reset_scope')
    require(mode in FIELDS and type(job) is dict, "unknown_native_pipeline_job")
    if mode == "probe":
        from .native_characterization import validate_job as validate_probe_job
        result = validate_probe_job(job)
        if job['schema_version'] >= 2:
            from .stopped_evidence import audit_stopped_state
            require(source_case is not None and source_case[0] == job['source_stopped'], 'probe_original_stopped_primary_required')
            audit_stopped_state(*source_case)
            result['source_primary_checked'] = True
        else:
            require(source_case is None, "cold_probe_does_not_import_learned_state")
        return result
    live = mode in ("train", "preflight") and type(job.get("schema_version")) is int and job["schema_version"] == 2
    diagnostic_threshold = mode == 'diagnostic-evaluate' and type(job.get('schema_version')) is int and job['schema_version'] == 2
    require(set(job) == FIELDS[mode] | {"kind", "schema_version", "sha256"} | ({"finalization_plan"} if live else set()) | ({'diagnostic_threshold'} if diagnostic_threshold else set())
            and job["kind"] == "timelearner_native_"+KINDS[mode]+"_job" and
            type(job["schema_version"]) is int and job["schema_version"] == (2 if live or diagnostic_threshold else 1), "unknown_native_pipeline_job")
    _digest(job)
    if diagnostic_threshold:
        number(job['diagnostic_threshold'])
    require(type(job["implementation_id"]) is str and bool(job["implementation_id"].strip()), "pipeline_implementation_missing")
    if mode in ("train", "preflight"):
        require(source_case is None, "cold_training_does_not_import_learned_state")
        config = job["configuration"]
        from .terminal_configuration import split_terminal_configuration
        _, terminal_policy = split_terminal_configuration(config)
        require(terminal_policy is None or not live, 'terminal_live_finalization_not_yet_supported')
        from .composite_configuration import project_training_configuration
        # Validate the policy envelope, but execute/hash the original record.
        # Effective support still requires the native strict codec/readback.
        project_training_configuration(config)
        from .native_model_spec import validate_model_spec
        validate_model_spec(config['model'])
        require(type(config) is dict and type(config["model"]) is dict and
                type(config["model"]["branch"]) is bool and type(config["run_id"]) is str and config["run_id"],
                "invalid_training_declaration")
        require(type(job["profile_archives"]) is list and len(job["profile_archives"]) <= 32 and
                all(type(p) is dict for p in job["profile_archives"]), "invalid_training_profiles")
        modes = job["optional_modes"]
        require(type(modes) is dict and set(modes) == {"sync_capacitance_trim", "post_train_tuning", "auto_calibrate_threshold"}
                and type(modes["sync_capacitance_trim"]) is int and modes["sync_capacitance_trim"] == 0 and
                modes["post_train_tuning"] is live and modes["auto_calibrate_threshold"] is False,
                "training_optional_modes_not_yet_supported")
        require(all(type(job[k]) is int and job[k] in (0, 1) for k in ("calculate_mode", "structure_build_mode")),
                "invalid_training_control_mode")
    else:
        require(source_case is not None, "pipeline_original_primary_source_required")
        _audit_source(job, source_case, mode, proof_source=proof_source)
        config = source_case[0]["configuration"]
        source = job["source_model_data"] if mode == "physical-model-evaluate" else job["source_solo"] if mode == "export" else job["source_stopped"] if mode == "diagnostic-evaluate" else job["source_recognition"]
        require(job["implementation_id"] == source["implementation_id"], "pipeline_implementation_changed")
    if mode != "export":
        require(job["owner_class"] == "NNeuronTimeLearner"+("Branch" if config["model"]["branch"] else "") and
                1 <= count(job["maximum_model_ticks"]) <= 1000000000, "pipeline_owner_or_tick_budget_invalid")
    if mode in ("evaluate", "diagnostic-evaluate", "physical-model-evaluate"):
        from .recognition_metrics import validate_response_criterion
        validate_response_criterion(job['criterion'])
        # Coverage and physical reset are independent declarations. Continuous
        # coverage is verified from every recorded boundary by the scorer;
        # preservation never implies that an unobserved gap may be ignored.
        require(job["coverage_policy"] in ("per_trial_windows", "continuous_native_stream"),
                "unknown_evaluation_coverage")
        trials = job["trials"]
        require(type(trials) is list and 1 <= len(trials) <= 10000 and type(job["run_id"]) is str and job["run_id"],
                "invalid_evaluation_trial_design")
        from .calibrated_evidence import REQUEST_FIELDS
        require(all(type(t) is dict and set(t) == REQUEST_FIELDS and t["run_id"] == job["run_id"] for t in trials),
                "invalid_evaluation_trial_scope")
        if historical_evaluation_reset:
            require(job['coverage_policy'] == 'per_trial_windows' and
                    all(t['reset_policy'] in ('reset_per_trial','preserve_neuron_dynamics') for t in trials) and
                    any(t['reset_policy']=='preserve_neuron_dynamics' for t in trials),
                    'unsupported_pipeline_historical_reset_scope')
        else:
            require(all(t['reset_policy'] in ('reset_per_trial','preserve_neuron_dynamics') for t in trials),
                    'pipeline_unknown_reset_policy')
        require(len({t["trial_id"] for t in trials}) == len(trials), "duplicate_evaluation_trial")
        if mode in ("diagnostic-evaluate", "physical-model-evaluate"):
            require(len(trials) >= 2 and {t["label"] for t in trials} == {"target", "foil"},
                    "incomplete_diagnostic_evaluation_labels")
    result = {"job_sha256": job["sha256"], "primary_source_checked": mode not in ("train", "preflight"),
              "effective_model_checked": False, "native_configuration_validation_required": True}
    if mode in ('evaluate','diagnostic-evaluate','physical-model-evaluate') and not historical_evaluation_reset and (
            job['coverage_policy'] == 'continuous_native_stream' or
            any(t['reset_policy'] == 'preserve_neuron_dynamics' for t in job['trials'])):
        # A new execution records this contract. Old preserve manifests retain
        # their old preflight through the explicit read-only historical adapter.
        # This declaration is not native execution attestation or a PASS.
        result['evaluation_presentation'] = dict(schema_version=1,
            coverage_policy=job['coverage_policy'],
            reset_policies=sorted({t['reset_policy'] for t in job['trials']}),
            complete_primary_observations_required=True, frozen_model_required=True)
    if mode == "physical-model-evaluate":
        result.update(data_only=True, source_training_evidence_checked=False, training_certificate_transferred=False)
    from .terminal_configuration import underlying_configuration_schema
    configuration_schema = underlying_configuration_schema(job['configuration']) if mode in ('train', 'preflight') else None
    if mode in ('train', 'preflight') and job['configuration'].get('schema_version') == 9:
        result['terminal_selection_declaration'] = dict(configuration_schema=9, base_schema=configuration_schema,
            policy=job['configuration']['terminal_selection'], native_effective_preflight_required=True,
            training_certificate_verified=False)
    if configuration_schema == 6:
        from .composite_configuration import composite_declaration_scope
        result['composite_measurement_declaration'] = composite_declaration_scope(job['configuration'])
    elif configuration_schema in (7,8):
        from .candidate_window_contract import configuration_view
        configuration_view(job['configuration'])
        result['composite_measurement_declaration'] = dict(configuration_schema=job['configuration']['schema_version'],protocol_schema=5,
            native_effective_preflight_required=True,live_measurement_admission_verified=False,
            training_certificate_verified=False)
    if live:
        from .live_training_worker import validate_live_plan
        result["finalization"] = validate_live_plan(job["finalization_plan"], config, job["implementation_id"])
    return result


def validate_job(mode, job, source_case=None, *, proof_source=None):
    """Admission of a new operation always uses the verified reset scope."""
    return _validate_job(mode,job,source_case,proof_source=proof_source)


def _artifact_records(directory, execution):
    if (Path(directory)/'recording-envelope.json').is_file():
        from .recording_audit import audit_recording_artifacts
        recording=audit_recording_artifacts(directory,execution)
        return {r['path'] for r in execution['artifacts']}-set(recording['auxiliary_paths'])
    records = execution["artifacts"]
    require(type(records) is list and all(type(r) is dict and set(r) == {"path", "bytes", "sha256"} and
            type(r["path"]) is str for r in records), "pipeline_artifact_schema")
    names = {r["path"] for r in records}
    require(len(names) == len(records), "duplicate_pipeline_artifact")
    composite = execution.get('schema_version') in (3,4,5,6)
    if composite:
        from .composite_primary import _paths, filesystem_primary_resolver
        _paths(list(names)); resolve = filesystem_primary_resolver(directory)
        for record in records:
            raw = resolve(record['path'])
            require(count(record['bytes']) == len(raw) and hashlib.sha256(raw).hexdigest() == record['sha256'],
                    'pipeline_artifact_changed')
        actual = set()
        for path in directory.rglob('*'):
            require(not path.is_symlink(), 'pipeline_artifact_symlink')
            if path.is_file() and path != directory/'execution.json':
                actual.add(path.relative_to(directory).as_posix())
        require(actual == names, 'pipeline_native_artifact_closure_changed')
        return names
    for r in records:
        path = PurePosixPath(r["path"])
        require(len(path.parts) == 1 and not path.is_absolute() and path.name not in (".", "..") and
                "\\" not in r["path"] and r == _record(directory/r["path"], directory), "pipeline_artifact_changed")
    require(names == {p.name for p in directory.iterdir() if p.is_file() and p.name != "execution.json"},
            "pipeline_native_artifact_closure_changed")
    return names


@_evidence_boundary
def _audit_execution(mode, directory, job, source_case=None, *, historical_evaluation_reset=False, proof_source=None):
    from .recording_proofs import job_proof_source
    with job_proof_source(directory,input_source=proof_source) as source:
        return _audit_execution_in_scope(mode,directory,job,source_case,historical_evaluation_reset=historical_evaluation_reset,proof_source=source)


def _audit_execution_in_scope(mode,directory,job,source_case=None,*,historical_evaluation_reset=False,proof_source=None):
    _validate_job(mode,job,source_case,historical_evaluation_reset=historical_evaluation_reset,proof_source=proof_source)
    if mode == "probe":
        from .native_characterization import audit_execution as audit_probe_execution
        require(load(Path(directory)/"job.json") == job, "pipeline_probe_job_changed")
        return audit_probe_execution(directory)
    directory = Path(directory)
    execution = load(directory/"execution.json");_digest(execution)
    live = mode == "train" and job["schema_version"] == 2
    from .terminal_configuration import underlying_configuration_schema
    configuration_schema = underlying_configuration_schema(job['configuration']) if mode in ('train', 'preflight') else None
    terminal = mode in ('train', 'preflight') and job['configuration'].get('schema_version') == 9
    recovery = configuration_schema == 8
    adaptive = configuration_schema in (7,8)
    composite = configuration_schema in (6,7,8)
    if composite or terminal:
        from .composite_measurement_contract import integral_number_view
        execution = integral_number_view(execution)
    from .composite_execution_evidence import EXTRA_FIELDS, audit_composite_execution
    if adaptive:
        from .candidate_window_execution_evidence import audit_candidate_window_execution as audit_composite_execution
    if recovery:
        from .candidate_window_recovery_execution_evidence import (EXTRA_FIELDS as RECOVERY_FIELDS,
            audit_candidate_window_recovery_execution as audit_composite_execution)
        EXTRA_FIELDS = EXTRA_FIELDS | RECOVERY_FIELDS
    if terminal:
        from .terminal_execution_evidence import EXTRA_FIELDS, audit_terminal_execution, audit_terminal_start_failure
    from .live_training_worker import EXECUTION_FIELDS as LIVE_EXECUTION_FIELDS
    require(set(execution) == COMMON_EXECUTION | EXECUTION_FIELDS[mode] | (LIVE_EXECUTION_FIELDS if live else set()) | (EXTRA_FIELDS if composite or terminal else set()) and
            execution["kind"] == "timelearner_native_"+EXECUTION_KINDS[mode]+"_execution" and
            type(execution["schema_version"]) is int and execution["schema_version"] == (6 if terminal else 5 if recovery else 4 if adaptive else 3 if composite else 2 if live else 1) and
            execution["job_sha256"] == job["sha256"] and load(directory/"job.json") == job and
            execution["evaluation_verdict"] is None, "pipeline_execution_scope_changed")
    names = _artifact_records(directory, execution)
    statuses = (("completed", "cancelled", "model_tick_budget_exhausted", "finalization_failed") if live else
                ("completed", "cancelled", "model_tick_budget_exhausted"))
    if composite and mode == 'train' and not live:
        statuses += ('training_start_failed',)
    require(execution["execution"] in statuses, "pipeline_execution_status_unknown")
    ticks = count(execution["model_ticks"])
    if mode != "export":
        config = job["configuration"] if mode in ("train", "preflight") else source_case[0]["configuration"]
        frequency = count(execution["frequency_hz"])
        require(frequency == config["model"]["frequency_hz"] and ticks <= job["maximum_model_ticks"] and
                equal(number(execution["model_time_end"])-number(execution["model_time_begin"]), ticks/frequency),
                "pipeline_clock_changed")
    if mode == "preflight":
        if terminal:
            audit_terminal_execution(execution, directory, names, mode=mode, job=job)
        elif composite:
            audit_composite_execution(execution, directory, names, mode=mode, base_version=1)
        require(execution["execution"] == "completed" and ticks == 0 and
                execution["training_started"] is False and execution["controller_state"] == "idle" and
                count(execution["reference_probes"]) == count(execution["observed_probes"]) == 0 and
                names == {"job.json", "initial-state.json"}, "preflight_started_training_or_has_extra_artifacts")
        initial = load(directory/"initial-state.json");_digest(initial)
        require(set(initial) == {"kind", "schema_version", "identity", "parameters", "configuration_sha256",
                "training_started", "dynamics_checkpoint", "sha256"} and
                initial["kind"] == "native_training_initial_state" and type(initial["schema_version"]) is int and
                initial["schema_version"] == 1 and initial["training_started"] is False and
                initial["dynamics_checkpoint"] is False and initial["configuration_sha256"] == sha(job["configuration"]),
                "preflight_initial_state_changed")
        identity = initial["identity"]
        require(identity["kind"] == "semantic_model_identity" and type(identity["schema_version"]) is int and
                identity["schema_version"] == 2 and identity["valid"] is True and identity["diagnostics"] == [] and
                identity["sha256"] == sha(identity["model"]) == execution["model_revision"],
                "preflight_model_binding_changed")
        from .native_model_spec import audit_initial_threshold
        audit_initial_threshold(job['configuration']['model'], identity)
        parameters, inputs = initial["parameters"], job["configuration"]["model"]["inputs"]
        require(type(parameters) is list and len(parameters) == len(inputs) and all(
                type(p) is dict and set(p) == {"length", "synapses", "resistance"} and
                count(p["length"]) == q["attachment"] and count(p["synapses"]) == q["synapses"] and
                number(p["resistance"]) > 0 and (q["resistance"] is None or p["resistance"] == q["resistance"])
                for p, q in zip(parameters, inputs)), "preflight_effective_parameters_changed")
        integration = execution["integration"]
        require(type(integration) is dict and set(integration) == {"valid", "reason", "channels"} and
                integration["valid"] is True and integration["reason"] == "", "preflight_integration_not_valid")
        channels = integration["channels"]
        require(type(channels) is list and bool(channels) and all(type(c) is dict and
                set(c) == {"path", "maximum_conductance", "maximum_step_gain"} and
                type(c["path"]) is str and bool(c["path"]) and number(c["maximum_conductance"]) >= 0 and
                0 <= number(c["maximum_step_gain"]) < 2 for c in channels) and
                len({c["path"] for c in channels}) == len(channels), "preflight_integration_channels_changed")
        return {"effective_initial_model_checked": True, "model_revision": execution["model_revision"],
                "input_count": len(parameters), "integration_channels": len(channels), "training_started": False,
                "native_execution_verified": False, "evaluation_verdict": None}
    if composite and mode == 'train' and execution['execution'] == 'training_start_failed':
        if terminal:
            return audit_terminal_start_failure(execution, directory, names, job)
        from .composite_execution_evidence import audit_composite_start_failure
        if adaptive:
            from .candidate_window_execution_evidence import audit_candidate_window_start_failure as audit_composite_start_failure
        if recovery:
            from .candidate_window_recovery_execution_evidence import audit_candidate_window_recovery_start_failure as audit_composite_start_failure
        return audit_composite_start_failure(execution, directory, names, job)
    if live:
        from .live_training_worker import audit_live_training
        from .native_model_spec import audit_initial_threshold
        audit_initial_threshold(job['configuration']['model'], load(directory/'initial-state.json')['identity'])
        return audit_live_training(directory, job, execution, names)
    if mode == "train":
        completed = execution["completed_boundary"]
        require(type(completed) is bool, "invalid_training_boundary")
        filename = "train_learned_state.json" if completed else "train_stopped_state.json"
        require(execution["package_path"] == filename and filename in names, "pipeline_training_package_missing")
        if completed:
            training_case = load_case(directory/filename)
            audit = audit_learned_state(*training_case)
        else:
            from .stopped_evidence import audit_stopped_state, load_case as load_stopped
            training_case = load_stopped(directory/filename)
            audit = audit_stopped_state(*training_case)
        # The tuple already owns the complete original package. Keeping an
        # independently decoded copy here doubles large composite history trees
        # while its primary evidence is audited. Reuse the very same object;
        # none of the model, cold-start or execution checks below is skipped.
        package = training_case[0]
        # A fresh service gives the first attempt its native session/1 identity.
        # The declared attempt id remains in execution.json; no physics changes.
        effective_config = {**job["configuration"], "run_id": job["configuration"]["run_id"]+"/session/1"}
        require((composite or package["configuration"] == effective_config) and package["implementation_id"] == job["implementation_id"] and
                execution["package_sha256"] == package["sha256"] and execution["model_revision"] == package["model_revision"] and
                execution["training_outcome"] == package["training_outcome"] and
                execution["attempt_id"] == job["configuration"]["run_id"], "pipeline_training_model_changed")
        initial = load(directory/"initial-state.json");_digest(initial)
        require(initial["training_started"] is False and initial["dynamics_checkpoint"] is False and
                initial["configuration_sha256"] == sha(job["configuration"]) and
                initial["identity"]["valid"] is True and
                initial["identity"]["sha256"] == sha(initial["identity"]["model"]), "pipeline_cold_initial_state_invalid")
        from .native_model_spec import audit_initial_threshold
        audit_initial_threshold(job['configuration']['model'], initial['identity'])
        inputs = job["configuration"]["model"]["inputs"]
        require(len(initial["parameters"]) == len(inputs) and all(
            p["length"] == declared["attachment"] and p["synapses"] == declared["synapses"] and
            (declared["resistance"] is None or p["resistance"] == declared["resistance"])
            for p, declared in zip(initial["parameters"], inputs)), "pipeline_cold_parameters_changed")
        if composite:
            from .composite_execution_evidence import audit_initial_planning_configuration
            audit_initial_planning_configuration(package['historical_state'] if terminal else package, job, initial)
        if terminal:
            audit_terminal_execution(execution, directory, names, mode=mode, job=job, package=package)
        elif composite:
            audit_composite_execution(execution, directory, names, mode=mode, base_version=1, package=package)
        require(execution["execution"] == "completed" or not completed, "interrupted_training_claims_completion")
        return {"training_audit": audit, "completed_boundary": completed, "training_outcome": package["training_outcome"],
                "native_execution_verified": False, "evaluation_verdict": None}
    model = load(directory/"model.json")
    require(execution["model_sha256"] == model["sha256"] and execution["model_revision"] == model["model_revision"],
            "pipeline_model_binding_changed")
    if mode == "export":
        require(execution["execution"] == "completed" and ticks == 0 and
                execution["source_solo_sha256"] == job["source_solo"]["sha256"] and
                model["source_solo"] == job["source_solo"] and model["conversion_spec"] == job["conversion_spec"],
                "pipeline_conversion_changed")
        return {"recognition_source_audit": audit_recognition_source(model, source_case),
                "native_execution_verified": False, "evaluation_verdict": None}
    diagnostic = mode == "diagnostic-evaluate"
    physical_data = mode == "physical-model-evaluate"
    diagnostic_audit = None
    if physical_data:
        require(model == job["source_model_data"] and execution["data_only"] is True
                and execution["source_boundary"] == model["source_boundary"]
                and all(execution[k] is False for k in ("training_certificate_transferred", "calibration_confirmed",
                                                        "controller_checkpoint_restored")),
                "pipeline_physical_data_or_authority_changed")
    elif diagnostic:
        from .diagnostic_recognition_evidence import audit_diagnostic_recognition
        threshold_candidate = job['schema_version'] == 2
        require(model['kind'] == ('timelearner_diagnostic_threshold_candidate' if threshold_candidate else 'timelearner_diagnostic_recognition_state'),
                'pipeline_diagnostic_model_kind_changed')
        context = model['source_recognition'] if threshold_candidate else model
        if threshold_candidate:
            require(number(model['threshold']) == number(job['diagnostic_threshold']), 'pipeline_diagnostic_threshold_changed')
        require(context["source_solo"] == job["source_stopped"] and context["conversion_spec"] == job["conversion_spec"]
                and execution["diagnostic_only"] is True and execution["source_stopped_sha256"] == job["source_stopped"]["sha256"]
                and execution["training_outcome"] == job["source_stopped"]["training_outcome"]
                and execution["training_reason"] == job["source_stopped"]["reason"], "pipeline_diagnostic_model_changed")
        if historical_evaluation_reset:
            # Recognition auditor2 required exact image-definition bytes. Its
            # archived result cannot inherit auditor3's XML portability scope.
            require(context['neuron']['class_definitions'] ==
                    context['source_solo']['neuron']['class_definitions'],
                    'historical_reset_recognition_images_not_byte_equal')
        diagnostic_audit = audit_diagnostic_recognition(model, source_case)
    else:
        require(model == job["source_recognition"], "pipeline_frozen_source_changed")
    require(model == load(directory/"model-after.json") and
            execution["run_id"] == job["run_id"] and count(execution["expected_trials"]) == len(job["trials"]) and
            count(execution["observed_trials"]) <= len(job["trials"]), "pipeline_frozen_model_or_design_changed")
    spec = load(directory/"evaluation.json")
    design = []
    for index, q in enumerate(job["trials"]):
        design.append({**{k: v for k, v in q.items() if k not in
            ("run_id", "pattern_isi", "maximum_samples", "record_threshold_potential")},
            "presentation_index": index, "observation": f"trial-{index}.json"})
    expected_spec = {"kind": "timelearner_physical_model_data_evaluation_spec" if physical_data else "timelearner_diagnostic_recognition_evaluation_spec" if diagnostic else "timelearner_recognition_evaluation_spec",
                     "schema_version": 1, "run_id": job["run_id"], "model_revision": model["model_revision"],
                     "coverage_policy": job["coverage_policy"], "criterion": job["criterion"], "trials": design}
    if diagnostic:
        expected_spec.update(diagnostic_only=True, source_stopped_sha256=job["source_stopped"]["sha256"], training_outcome=job["source_stopped"]["training_outcome"])
    if physical_data:
        expected_spec.update(data_only=True, source_boundary=model["source_boundary"])
    require(spec == expected_spec, "pipeline_evaluation_design_changed")
    metrics = None
    if execution["execution"] == "completed":
        require(execution["observed_trials"] == len(design), "pipeline_evaluation_incomplete")
        if physical_data:
            from .recognition_metrics import load_physical_model_data_evaluation, score_physical_model_data_evaluation
            metrics = score_physical_model_data_evaluation(*load_physical_model_data_evaluation(directory/"evaluation.json"), model)
        elif diagnostic:
            from .recognition_metrics import load_diagnostic_evaluation, score_diagnostic_recognition_evaluation
            metrics = score_diagnostic_recognition_evaluation(*load_diagnostic_evaluation(directory/"evaluation.json"), model, source_case)
        else:
            metrics = score_recognition_evaluation(*load_evaluation(directory/"evaluation.json", proof_source=proof_source), model, proof_source=proof_source)
        require(metrics["validity"] == "valid", "pipeline_evaluation_invalid")
    return {"frozen_model_verified": True, **({"diagnostic_only": True, "source_diagnostic_audit": diagnostic_audit} if diagnostic else {}),
            **({"data_only": True, "source_training_evidence_checked": False} if physical_data else {}),
            "metrics": metrics, "native_execution_verified": False, "evaluation_verdict": None}


def audit_execution(mode, directory, job, source_case=None, *, proof_source=None):
    return _audit_execution(mode,directory,job,source_case,proof_source=proof_source)


def _structured_live_exit(mode, job, process, directory):
    """Historical schema-1 run-manifest policy; preserve archived interpretation."""
    return (mode == "train" and job["schema_version"] == 2 and process["execution"] == "process_error" and
            type(process["returncode"]) is int and process["returncode"] == 2 and
            (Path(directory)/"execution.json").is_file())


def _structured_training_exit(mode, job, process, directory):
    """A nonzero native Train result is auditable, never automatically successful.

    The caller must still audit signed native data, owned runtime and the stopped
    boundary, and reject a completed-execution claim paired with exit code 2.
    """
    return (mode in ("train", "diagnostic-evaluate", "probe") and type(job.get("schema_version")) is int and
            job["schema_version"] in ((1, 2, 3, 4, 5, 6, 7) if mode == "probe" else (1, 2))
            and process["execution"] == "process_error" and type(process["returncode"]) is int
            and process["returncode"] == 2 and (Path(directory)/"execution.json").is_file())


def _snapshot_source(source, destination, *, diagnostic=False, physical_data=False):
    source = Path(source).resolve(strict=True)
    if (source.parent/'recording-envelope.json').is_file():
        from .recording_audit import copy_recorded_source
        return copy_recorded_source(source,destination)
    if physical_data:
        from .physical_model_data_evidence import audit_physical_model_data
        audit_physical_model_data(load(source), frozen=True)
        require(source.is_file() and not source.is_symlink(), "pipeline_source_missing_or_symlink")
        destination.mkdir()
        (destination/source.name).write_bytes(source.read_bytes())
        return destination/source.name
    stem = source.name.removesuffix("_stopped_state.json" if diagnostic else "_learned_state.json")
    package = load(source)
    terminal_composite = (package.get('schema_version') == 8 and
                          package.get('historical_state', {}).get('schema_version') in (5,6,7))
    if package.get('schema_version') in (5,6,7) or terminal_composite:
        from .composite_package_evidence import audit_composite_package
        from .composite_primary import capture_primary_blobs, write_primary_snapshot, _paths, filesystem_primary_resolver
        summary_path = source.with_name(stem + ('_stopped_summary.json' if diagnostic else '_learned_summary.json'))
        summary = load(summary_path) if summary_path.exists() else None
        # The supplied files are the transfer source. Embedded trace bytes must
        # not hide a missing or modified external primary, including package7.
        if terminal_composite:
            from .terminal_package_evidence import audit_terminal_package
            audit_terminal_package(package, summary, {}, {}, external_resolver=filesystem_primary_resolver(source.parent))
            archive = package['historical_state']['measurement_archive']
        else:
            audit_composite_package(package, summary, external_resolver=filesystem_primary_resolver(source.parent))
            archive = package['measurement_archive']
        references = [trial['primary_ref'] for group in archive['records'] for trial in group['raw_trials']]
        primary = capture_primary_blobs(archive['primary_blobs'], references, archive['maximum_total_primary_bytes'])
        _paths(list(primary) + [source.name] + ([summary_path.name] if summary is not None else []))
        write_primary_snapshot(primary, destination)
        (destination/source.name).write_bytes(source.read_bytes())
        if summary is not None:
            (destination/summary_path.name).write_bytes(summary_path.read_bytes())
        return destination/source.name
    files = [source, source.with_name(stem+("_stopped_summary.json" if diagnostic else "_learned_summary.json"))]
    for p in sorted(source.parent.glob(stem+("_stopped_trial_*.json" if diagnostic else "_state_trial_*.json"))):
        files.extend((p, p.with_suffix(".csv")))
    destination.mkdir()
    for p in files:
        require(not p.is_symlink() and p.is_file(), "pipeline_source_missing_or_symlink")
        (destination/p.name).write_bytes(p.read_bytes())
    return destination/source.name


@_evidence_boundary
def run_job(mode, job_path, source_path, runtime_path, output, maximum_wall_seconds, *, process_policy=None,
            job_source_transport=None, monitor=None, recording_policy=None, maximum_input_recording_bytes=None):
    from .recording_source_jobs import source_job_scope, CAPABILITY
    with ExitStack() as scopes:
        document,proof_source,source_envelope=scopes.enter_context(source_job_scope(job_path,[CAPABILITY]))
        return _run_job(mode,job_path,source_path,runtime_path,output,maximum_wall_seconds,
            process_policy=process_policy,job_source_transport=job_source_transport,monitor=monitor,
            recording_policy=recording_policy,job_document=document,proof_source=proof_source,
            source_envelope=source_envelope,maximum_input_recording_bytes=maximum_input_recording_bytes,scopes=scopes)


def _run_job(mode, job_path, source_path, runtime_path, output, maximum_wall_seconds, *, process_policy,
             job_source_transport, monitor, recording_policy, job_document, proof_source,
             source_envelope, maximum_input_recording_bytes, scopes):
    """Run one job; an optional operational monitor receives None before launch
    and the actual contained state while running. It changes no model/job data.
    A raised monitor error propagates through the existing whole-group cleanup.
    """
    require(monitor is None or callable(monitor), 'pipeline_monitor_not_callable')
    policy = validate_policy(process_policy, maximum_wall_seconds)
    require(monitor is None or policy is not None, 'pipeline_monitor_requires_containment')
    if monitor is not None:
        monitor(None)
    job = job_document
    if job.get('kind') == 'timelearner_recorded_job':
        from .recording_policy import unwrap_job
        from .recording_run import CAPABILITIES
        job, supplied_policy = unwrap_job(job, CAPABILITIES)
        require(recording_policy is None or recording_policy == supplied_policy,
                'recording_conflicting_policy')
        recording_policy = supplied_policy
    source_case = _load_source_case(mode, Path(source_path).resolve(strict=True)) if source_path is not None else None
    preflight = validate_job(mode, job, source_case, proof_source=proof_source)
    # Native78 and paired Classic/Branch Console completed/restored controls
    # admit the versioned wire. New terminal Train requires whole-group ownership;
    # this does not recommend every controller/physics mode or certify convergence.
    require(not (mode == 'train' and job['configuration'].get('schema_version') == 9) or policy is not None,
            'terminal_training_requires_contained_process')
    require(mode != "physical-model-evaluate" or policy is not None, "physical_data_evaluation_requires_contained_process")
    runtime = load(Path(runtime_path).resolve(strict=True));executable = verify_runtime(runtime)
    require(number(maximum_wall_seconds) > 0, "invalid_pipeline_wall_budget")
    from .native_cli import inspect_native_cli
    from .job_source_transport import TRANSPORT,make_envelope
    file_source=job_source_transport is not None
    require(job_source_transport is None or job_source_transport==TRANSPORT,
            'pipeline_unknown_job_source_transport')
    require(not file_source or (mode in ('export','evaluate','diagnostic-evaluate','physical-model-evaluate') and
            source_path is not None and policy is not None), 'pipeline_file_source_requires_contained_source_job')
    cli = inspect_native_cli(runtime,[mode],require_file_source=True) if file_source else inspect_native_cli(runtime,[mode])
    recording_envelope = None
    if recording_policy is not None:
        from .recording_run import prepare
        recording_envelope = prepare(job, recording_policy, mode, cli,
                                     contained=policy is not None, file_source=file_source)
    if source_envelope is not None:
        from .recording_source_jobs import CAPABILITY
        require(recording_envelope is not None, 'recording_sources_require_recorded_job')
        require(CAPABILITY in cli['help_text'].split(), 'runtime_recording_source_capability_missing')
        require(type(maximum_input_recording_bytes) is int and maximum_input_recording_bytes > 0,
                'recording_source_copy_budget_required')
    if monitor is not None:
        monitor(None)
    output = Path(output).resolve();output.mkdir(parents=True, exist_ok=False)
    _write(output/"runtime-cli-interface.json", cli)
    inputs = output/"input";inputs.mkdir();source_relative = None
    if source_path is not None:
        # Preflight is a small value record. Release its parsed source before
        # the snapshot performs its own full audit and the captured bytes are
        # reloaded below. Retaining the old tree until the assignment completes
        # needlessly overlaps several full model/history copies. The snapshot,
        # primary checks and preflight equality guard remain unchanged.
        source_case = None
        snapshot = _snapshot_source(source_path, inputs/"source", diagnostic=mode == "diagnostic-evaluate" or mode == "probe",
                                    physical_data=mode == "physical-model-evaluate")
        source_case = _load_source_case(mode, snapshot);source_relative = snapshot.relative_to(output).as_posix()
        require(validate_job(mode, job, source_case, proof_source=proof_source) == preflight, "pipeline_source_changed_during_snapshot")
    _write(inputs/"job.json", job)
    native_job_path=inputs/"job.json"
    transport_record={}
    if file_source:
        native_job_path=inputs/"native-job-source.json"
        envelope=make_envelope(job,snapshot,inputs)
        _write(native_job_path,envelope)
        transport_record={'transport':TRANSPORT,'path':'input/native-job-source.json'}
    if recording_envelope is not None:
        native_job_path=inputs/"recorded-job.json"
        _write(native_job_path,recording_envelope)
    portable_source_envelope=None
    if source_envelope is not None:
        from .recording_source_jobs import snapshot_source_envelope, wrap_source_job
        portable_source_envelope=snapshot_source_envelope(source_envelope,Path(job_path).resolve(strict=True).parent,
            inputs,maximum_bytes=maximum_input_recording_bytes)
        portable_source_envelope=wrap_source_job(recording_envelope,portable_source_envelope['recording_sources'])
        from .recording_proofs import ProofContext
        proof_source=scopes.enter_context(ProofContext(inputs,portable_source_envelope['recording_sources']))
        require(validate_job(mode,job,source_case,proof_source=proof_source)==preflight,
                'pipeline_proof_source_changed_during_snapshot')
        native_job_path=inputs/'recorded-source-job.json'
        _write(native_job_path,portable_source_envelope)
    if policy is not None:
        _write(inputs/"process-policy.json", policy)
    executor = execute if policy is None else execute_native
    options = ({"cooperative_capture": mode in ("preflight", "probe")} if policy is None else {"policy": policy})
    if monitor is not None:
        monitor(None)
        options['monitor'] = monitor
    # The manifest owns the native loader settings. Keep the executor's equality
    # guard; restore the Python caller's environment even if execution fails.
    with applied_loader_environment(runtime):
        process = executor(runtime, ["--app-ini", str(Path(runtime["app_ini"]["path"]).resolve(strict=True)),
            "--timelearner-"+mode, str(native_job_path), "--timelearner-output", str(output/"native")],
            executable.parent, output/"process", maximum_wall_seconds, **options)
    verify_runtime(runtime)
    audit = None
    from .operational_diagnostics import permits_positive_audit
    operational_clear = permits_positive_audit(output/'process', process.get('operational_diagnostics'))
    if operational_clear and (process["execution"] == "completed" or _structured_training_exit(mode, job, process, output/"native")):
        from .artifact_context import artifact_scope
        scopes.enter_context(artifact_scope(output/'native'))
        require(process["runtime_provenance"] == "loaded_files_captured", "pipeline_loaded_runtime_missing")
        audit = audit_execution(mode, output/"native", job, source_case, proof_source=proof_source)
        if process["execution"] != "completed":
            require(load(output/"native/execution.json")["execution"] != "completed", "pipeline_nonzero_claims_completed_execution")
    recording_record = {}
    if recording_envelope is not None:
        from .recording_run import summary
        recording_record = {'recording': summary(output/'native',job,recording_envelope,auditable=audit is not None)}
        if portable_source_envelope is not None:
            from .recording_source_jobs import bind_input_summary
            recording_record['recording']=bind_input_summary(output/'native',recording_record['recording'],
                portable_source_envelope,auditable=audit is not None,expected_input_path=str(native_job_path))
    result = {"kind": "timelearner_native_pipeline_run_manifest", **recording_record, "schema_version": 6 if recording_envelope is not None else 5 if file_source else 4 if policy is not None else 3 if mode == "diagnostic-evaluate" else 2, "operation": mode,
        **({"process_policy": policy} if policy is not None else {}),
        **({'job_source_transport':transport_record} if file_source else {}),
        "execution": process["execution"], "validity": "valid" if audit else "unverified_execution",
        "job_sha256": job["sha256"], "source_package_path": source_relative,
        "runtime_fingerprint": runtime["runtime_fingerprint"], "source_closure": runtime["source_closure"],
        "preflight": preflight, "analysis": audit,
        "analysis_code": [{"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                          for p in sorted(Path(__file__).parent.glob("*.py"))],
        "artifacts": [_record(p, output) for p in _artifact_files(output)],
        "independent_partition_verified": False, "evaluation_verdict": None}
    _write(output/"run-manifest.json", _signed(result))
    return result


def _historical_reset_analysis(old, current, mode, job):
    """Project only the audited recognition2 -> recognition3 metadata change.

    Every numerical field, source audit and threshold proof remains identical.
    The native audit above additionally enforces the original image byte scope.
    """
    if old == current and sha(old) == sha(current):
        return current
    require(mode == 'diagnostic-evaluate' and type(old) is dict and type(current) is dict,
            'unsupported_historical_reset_analysis_transition')

    def recognition(previous, measured):
        require(type(previous) is dict and type(measured) is dict and
                type(previous.get('auditor_version')) is int and previous['auditor_version'] == 2 and
                type(measured.get('auditor_version')) is int and measured['auditor_version'] == 3 and
                'storage_images' not in previous and
                type(measured.get('storage_images')) is dict and
                measured['storage_images'].get('xml_documents_byte_equal') is True,
                'unsupported_historical_reset_recognition_version')
        images = measured['storage_images']
        require(set(images) == {'comparison','definitions','storage_images_sha256',
                               'xml_documents_byte_equal','native_xml_reconstruction_verified'} and
                images['comparison'] == 'validated-semantic-storage-images-v1' and
                type(images['definitions']) is int and images['definitions'] >= 0 and
                type(images['storage_images_sha256']) is str and
                len(images['storage_images_sha256']) == 64 and
                all(c in '0123456789abcdef' for c in images['storage_images_sha256']) and
                images['native_xml_reconstruction_verified'] is False,
                'unsupported_historical_reset_image_audit')
        projected = {k:v for k,v in measured.items() if k != 'storage_images'}
        projected['auditor_version'] = 2
        require(previous == projected and sha(previous) == sha(projected),
                'historical_reset_recognition_analysis_changed')
        return projected

    def diagnostic(previous, measured):
        if job['schema_version'] == 1:
            return recognition(previous, measured)
        require(job['schema_version'] == 2 and type(previous) is dict and type(measured) is dict and
                previous.get('schema_version') == measured.get('schema_version') == 1,
                'unsupported_historical_reset_threshold_proof')
        return {**measured, 'source_audit': recognition(previous['source_audit'], measured['source_audit'])}

    projected = {**current,
        'source_diagnostic_audit': diagnostic(old['source_diagnostic_audit'], current['source_diagnostic_audit']),
        'metrics': {**current['metrics'], 'source_diagnostic_audit': diagnostic(
            old['metrics']['source_diagnostic_audit'], current['metrics']['source_diagnostic_audit'])}}
    require(old == projected and sha(old) == sha(projected), 'historical_reset_evaluation_analysis_changed')
    return projected


@_evidence_boundary
def audit_run_manifest(path, *, historical_analysis=None):
    with ExitStack() as scopes:
        return _audit_run_manifest(path,historical_analysis=historical_analysis,scopes=scopes)


def _audit_run_manifest(path, *, historical_analysis, scopes):
    """Recompute portable source, native result and process/runtime bindings."""
    require(historical_analysis in (None, 'learned-v2-no-capacitance',
                                   'training-v3-no-capacitance-history',
                                   'evaluation-v1-native-reset-policy'), 'unknown_pipeline_historical_adapter')
    historical_reset = historical_analysis == 'evaluation-v1-native-reset-policy'
    path = Path(path).resolve(strict=True);root = path.parent
    manifest = load(path);_digest(manifest)
    contained = type(manifest.get("schema_version")) is int and manifest["schema_version"] in (4,5,6)
    file_source = type(manifest.get('schema_version')) is int and manifest['schema_version']==5
    recorded = manifest.get("schema_version") == 6
    require(set(manifest) == {"kind", "schema_version", "operation", "execution", "validity", "job_sha256",
            "source_package_path", "runtime_fingerprint", "source_closure", "preflight", "analysis", "analysis_code",
            "artifacts", "independent_partition_verified", "evaluation_verdict", "sha256"} | ({"process_policy"} if contained else set()) | ({'job_source_transport'} if file_source else set()) | ({'recording'} if recorded else set()) and
            manifest["kind"] == "timelearner_native_pipeline_run_manifest" and
            type(manifest["schema_version"]) is int and manifest["schema_version"] in (1, 2, 3, 4, 5, 6) and
            (contained or (manifest["schema_version"] == 3) == (manifest["operation"] == "diagnostic-evaluate")) and
            manifest["operation"] in FIELDS and manifest["independent_partition_verified"] is False and
            manifest["evaluation_verdict"] is None, "unknown_native_pipeline_run_manifest")
    records = manifest["artifacts"]
    require(type(records) is list and all(type(r) is dict and set(r) == {"path", "bytes", "sha256"} and
            type(r["path"]) is str for r in records), "pipeline_run_artifact_schema")
    names = {r["path"] for r in records}
    require(len(names) == len(records) and names == {p.relative_to(root).as_posix() for p in _artifact_files(root)
            if p != path}, "pipeline_run_artifact_closure_changed")
    for r in records:
        relative = PurePosixPath(r["path"])
        require(not relative.is_absolute() and ".." not in relative.parts and "\\" not in r["path"], "pipeline_artifact_escape")
        actual = root/r["path"]
        require(actual.resolve(strict=True).is_relative_to(root) and _record(actual, root) == r, "pipeline_run_artifact_changed")
    mode = manifest["operation"];source = manifest["source_package_path"];source_case = None
    require(not historical_reset or mode in ('evaluate','diagnostic-evaluate','physical-model-evaluate'),
            'unsupported_pipeline_historical_reset_scope')
    job = load(root/"input/job.json")
    native_job_relative='input/job.json'
    recording_envelope = None
    proof_source=None;source_envelope=None
    if recorded:
        from .recording_run import prepare
        native_job_relative='input/recorded-job.json'
        require(native_job_relative in names, 'recording_input_missing')
        cli=load(root/'runtime-cli-interface.json')
        recording_envelope=prepare(job,manifest['recording']['effective_policy'],mode,cli,
                                   contained=contained,file_source=file_source)
        require(load(root/native_job_relative)==recording_envelope, 'recording_input_changed')
        if 'input_sources' in manifest['recording']:
            from .recording_source_jobs import unwrap_source_job, CAPABILITY
            from .recording_proofs import ProofContext
            native_job_relative='input/recorded-source-job.json'
            require(native_job_relative in names, 'recording_source_input_missing')
            source_envelope=load(root/native_job_relative)
            inner,declarations=unwrap_source_job(source_envelope,[CAPABILITY])
            require(inner==recording_envelope,'recording_source_inner_changed')
            require(CAPABILITY in cli['help_text'].split(),'runtime_recording_source_capability_missing')
            proof_source=scopes.enter_context(ProofContext(root/'input',declarations))
    if file_source:
        from .job_source_transport import TRANSPORT,verify_envelope
        require(manifest['job_source_transport']=={'transport':TRANSPORT,'path':'input/native-job-source.json'} and
                type(source) is str and source in names and mode in ('export','evaluate','diagnostic-evaluate','physical-model-evaluate'),
                'pipeline_job_source_transport_schema')
        native_job_relative='input/native-job-source.json'
        require(native_job_relative in names, 'pipeline_job_source_transport_missing')
        verify_envelope(load(root/native_job_relative),job,root/source,root/'input')
        cli=load(root/'runtime-cli-interface.json')
        require('checked-file-source-v1' in cli['help_text'], 'pipeline_file_source_capability_missing')
    if mode in ("train", "preflight") or (mode == "probe" and job['schema_version'] == 1):
        require(source is None, "pipeline_cold_training_has_source")
    else:
        require(type(source) is str and source in names and PurePosixPath(source).parent == PurePosixPath("input/source"),
                "pipeline_source_path_changed")
        source_case = _load_source_case(mode, root/source)
    require(manifest["job_sha256"] == job["sha256"] and
            _validate_job(mode,job,source_case,historical_evaluation_reset=historical_reset,proof_source=proof_source) == manifest["preflight"],
            "pipeline_run_preflight_changed")
    process, runtime = load(root/"process/result.json"), load(root/"process/runtime.json")
    from .runtime import digest_json, runtime_content_identity
    require(manifest["execution"] == process["execution"] and manifest["runtime_fingerprint"] ==
            process["runtime_fingerprint"] == runtime["runtime_fingerprint"] == digest_json(runtime_content_identity(runtime)) and
            manifest["source_closure"] == runtime["source_closure"], "pipeline_run_runtime_changed")
    if contained:
        policy = validate_policy(manifest["process_policy"])
        require(policy is not None and load(root/"input/process-policy.json") == policy, "pipeline_process_policy_changed")
        auditable = process["execution"] == "completed" or _structured_training_exit(mode, job, process, root/"native")
        request = audit_contained_attempt(root/"process", runtime, policy, auditable=auditable)
    else:
        request = load(root/"process/request.json")
    arguments = request["arguments"]
    capture_arguments = (type(arguments) is list and len(arguments) == 8 and (contained or mode in ("preflight", "probe")) and
                         arguments[6] == "--timelearner-capture-directory")
    require(type(arguments) is list and len(arguments) == (8 if capture_arguments else 6) and all(type(a) is str for a in arguments) and
            arguments[:6:2] == ["--app-ini", "--timelearner-"+mode, "--timelearner-output"] and
            arguments[1] == runtime["app_ini"]["path"], "pipeline_process_arguments_changed")
    output = PurePosixPath(arguments[5])
    require(output.is_absolute() and output.name == "native" and
            PurePosixPath(arguments[3]) == output.parent/native_job_relative and
            request["working_directory"] == str(PurePosixPath(runtime["executable"]["path"]).parent) and
            number(request["maximum_wall_seconds"]) > 0 and request["model_time"] is None, "pipeline_process_scope_changed")
    structured_exit = _structured_live_exit if manifest["schema_version"] == 1 else _structured_training_exit
    from .operational_diagnostics import permits_positive_audit
    operational_clear = permits_positive_audit(root/'process', process.get('operational_diagnostics'))
    auditable = operational_clear and (process["execution"] == "completed" or structured_exit(mode, job, process, root/"native"))
    if auditable:
        from .native_evidence import load_json
        owned = load(root/"process/owned-process.json");loaded = load_json(root/"process/loaded-files.json")
        require(type(loaded) is list and all(type(r) is dict and set(r) == {"path", "size", "sha256"} and
                type(r["path"]) is str and PurePosixPath(r["path"]).is_absolute() and
                type(r["size"]) is int and r["size"] >= 0 and type(r["sha256"]) is str and
                len(r["sha256"]) == 64 and all(c in "0123456789abcdef" for c in r["sha256"]) for r in loaded),
                "pipeline_loaded_files_schema_changed")
        require(len({r["path"] for r in loaded}) == len(loaded) and
                {k: runtime["executable"][k] for k in ("path", "size", "sha256")} in loaded and
                owned["executable"] == runtime["executable"]["path"] and
                owned["executable_sha256"] == runtime["executable"]["sha256"] and
                owned["runtime_fingerprint"] == runtime["runtime_fingerprint"] and count(owned["pid"]) > 0 and
                process["returncode"] == (0 if process["execution"] == "completed" else 2) and process["ownership_scope"] == ("bound_cgroup" if contained else "launched_executable_only") and
                process["runtime_provenance"] == "loaded_files_captured", "pipeline_owned_runtime_changed")
    if auditable:
        from .artifact_context import artifact_scope
        scopes.enter_context(artifact_scope(root/'native'))
    audit = _audit_execution(mode,root/"native",job,source_case,historical_evaluation_reset=historical_reset,proof_source=proof_source) if auditable else None
    if mode in ("preflight", "probe") and auditable:
        arguments = request["arguments"]
        if "--timelearner-capture-directory" in arguments:
            require(arguments.count("--timelearner-capture-directory") == 1,
                    "cooperative_capture_argument_changed")
            index = arguments.index("--timelearner-capture-directory")
            require(index+1 < len(arguments) and PurePosixPath(arguments[index+1]).name == "process",
                    "cooperative_capture_argument_changed")
            require(type(arguments) is list and len(arguments) == 8 and
                    arguments[::2] == ["--app-ini", "--timelearner-"+mode, "--timelearner-output",
                                      "--timelearner-capture-directory"] and
                    arguments[1] == runtime["app_ini"]["path"] and
                    PurePosixPath(arguments[3]).name == PurePosixPath(native_job_relative).name and
                    PurePosixPath(arguments[3]).parent.name == "input" and
                    PurePosixPath(arguments[5]).name == "native" and
                    PurePosixPath(arguments[3]).parents[1] == PurePosixPath(arguments[5]).parent ==
                    PurePosixPath(arguments[7]).parent, "cooperative_capture_argument_changed")
            for filename, kind in (("capture-ready.json", "native_runtime_capture_ready"),
                                   ("capture-ack.json", "native_runtime_capture_ack")):
                record = load(root/"process"/filename)
                require(type(record) is dict and type(record.get("schema_version")) is int and
                        type(record.get("pid")) is int and record == {"kind": kind, "schema_version": 1,
                        "pid": owned["pid"], "start_ticks": owned["start_ticks"]}, "cooperative_capture_identity_changed")
        else:
            require(not (root/"process/capture-ready.json").exists() and not (root/"process/capture-ack.json").exists(),
                    "cooperative_capture_argument_missing")
    if auditable and process["execution"] != "completed":
        require(load(root/"native/execution.json")["execution"] != "completed", "pipeline_nonzero_claims_completed_execution")
    if recorded:
        from .recording_run import summary
        expected_recording=summary(root/'native',job,recording_envelope,auditable=audit is not None)
        if source_envelope is not None:
            from .recording_source_jobs import bind_input_summary
            expected_recording=bind_input_summary(root/'native',expected_recording,source_envelope,
                auditable=audit is not None,expected_input_path=request['arguments'][3])
        require(manifest['recording']==expected_recording,
                'recording_manifest_changed')
    comparison = audit
    adapter_used = False
    if historical_analysis is not None and not historical_reset:
        # Recompute with the current auditor first. Only an explicitly selected,
        # known schema transition may project its result into the archived shape.
        # The final equality still checks every other field and all native/runtime
        # bindings above remain mandatory. Do not strip arbitrary version fields.
        require(mode == 'train' and type(audit) is dict and
                type(manifest['analysis']) is dict and type(audit.get('training_audit')) is dict and
                type(manifest['analysis'].get('training_audit')) is dict,
                'unsupported_pipeline_historical_analysis')
        old, current = manifest['analysis']['training_audit'], audit['training_audit']
        require(type(old.get('auditor_version')) is int and
                type(current.get('auditor_version')) is int and
                'capacitance_history' not in old and 'capacitance_history' not in current,
                'unsupported_pipeline_historical_analysis')
        if historical_analysis == 'learned-v2-no-capacitance':
            require(manifest['schema_version'] == 1 and audit.get('completed_boundary') is True and
                    old['auditor_version'] == 2 and 'capacitance_state' not in old and
                    current['auditor_version'] in (3, 5) and 'capacitance_state' in current and
                    current['capacitance_state'] is None, 'unsupported_pipeline_historical_analysis')
            projected = {**current, 'auditor_version': 2};projected.pop('capacitance_state')
        else:
            completed = audit.get('completed_boundary')
            require(type(completed) is bool and old['auditor_version'] == 3 and
                    current['auditor_version'] == (5 if completed else 4) and
                    'capacitance_state' in old and 'capacitance_state' in current,
                    'unsupported_pipeline_historical_analysis')
            projected = {**current, 'auditor_version': 3}
        comparison = {**audit, 'training_audit': projected};adapter_used = True
    elif historical_reset:
        # This known audit-metadata transition never changes observations or
        # numerical results and cannot authorize a new native operation.
        comparison = _historical_reset_analysis(manifest['analysis'], audit, mode, job)
        adapter_used = True
    require(manifest["analysis"] == comparison and manifest["validity"] == ("valid" if audit else "unverified_execution"),
            "pipeline_run_analysis_changed")
    result = {"run_evidence_consistent": True, "operation": mode, "native_execution_verified": False,
            "independent_partition_verified": False, "evaluation_verdict": None}
    if adapter_used:result['historical_analysis_adapter'] = historical_analysis
    if historical_reset:
        result.update(new_execution_permitted=False,continuous_production_runner_verified=False)
    return result
