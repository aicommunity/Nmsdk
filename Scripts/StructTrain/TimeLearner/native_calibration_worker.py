"""Production Console calibration, owned execution and full-grid model binding.

This runs a saved recognition model. It does not perform Train, prove independent
data partitioning or replace the full experiment scheduler/ConditionSpec pipeline.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import re
from functools import wraps

from .calibrated_evidence import REQUEST_FIELDS
from .calibration import RULE, _validate_spec, calibration_dataset_digest, validate_trial_design
from .calibration_transaction_evidence import audit_native_calibration_transaction
from .learned_evidence import load_case
from .model_identity import canonical_model_sha256 as sha
from .native_evidence import EvidenceError, count, equal, load, load_json, number, require
from .process_runner import execute, verify_runtime
from .native_process_policy import validate_policy, execute_native, audit_contained_attempt
from .recognition_evidence import audit_recognition_source

JOB_FIELDS = {"kind", "schema_version", "owner_class", "implementation_id", "frequency_hz",
              "maximum_model_ticks", "source_recognition", "thresholds", "maximum_candidates",
              "specification", "trials", "sha256"}
SPEC_FIELDS = {"protocol", "data_partition_id", "attempt_id", "clock_id", "criterion"}
POST_TUNE_FIELDS = {"mode", "metric", "canonical_floor", "canonical_last", "resistance_bounds", "search_passes",
                    "maximum_candidates", "maximum_recorded_samples", "minimum_positive_gap"}
EXECUTION_FIELDS = {"kind", "schema_version", "execution", "job_sha256", "attempt_id",
                    "source_recognition_sha256", "model_sha256", "model_revision", "transaction_sha256",
                    "calibration_status", "frequency_hz", "model_ticks", "model_time_begin", "model_time_end",
                    "artifacts", "runtime_provenance_external", "evaluation_verdict", "sha256"}


def _evidence_boundary(function):
    @wraps(function)
    def checked(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except EvidenceError:
            raise
        except (KeyError, TypeError, ValueError, IndexError, OverflowError, ZeroDivisionError) as error:
            raise EvidenceError("malformed_native_calibration_worker:"+str(error)) from error
    return checked


def _signed(value):
    return {**value, "sha256": sha(value)}


def _digest(value):
    require(value.get("sha256") == sha({k: v for k, v in value.items() if k != "sha256"}), "worker_digest_mismatch")


def _write(path, value):
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8"))


def _record(path, root):
    require(not path.is_symlink() and path.is_file(), "worker_artifact_missing_or_symlink")
    size, digest = 0, hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024**2), b""):
            size += len(chunk)
            digest.update(chunk)
    return {"path": path.relative_to(root).as_posix(), "bytes": size, "sha256": digest.hexdigest()}


def _artifact_files(root):
    """Keep real primary files; validate, but do not duplicate glog aliases.

    Rdk creates severity aliases in the private native event-log directory.
    Only a basename alias to a regular log owned by this recorded process is
    permitted. All other symlinks, including directory links, remain invalid.
    The same inventory is used when publishing and when auditing a run.
    """
    root = Path(root)
    log_directory = root/"native.events-log/EventsLog"
    files = []

    def owned_log(path):
        pid = load(root/"process/owned-process.json")["pid"]
        require(type(pid) is int and pid > 0 and
                re.fullmatch(r"NeuroModeler\.[^/]+\.log\.(INFO|WARNING|ERROR|FATAL)\.\d{8}-\d{6}\."+str(pid), path.name)
                is not None, "worker_event_log_owner_mismatch")

    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            require(path.parent == log_directory and path.name in
                    {"NeuroModeler."+s for s in ("INFO", "WARNING", "ERROR", "FATAL")},
                    "worker_artifact_missing_or_symlink")
            target_name = os.readlink(path)
            require(target_name not in ("", ".", "..") and
                    "/" not in target_name and "\\" not in target_name,
                    "worker_event_log_alias_escape")
            target = path.parent/target_name
            require(not target.is_symlink() and target.is_file(), "worker_event_log_alias_target_invalid")
            owned_log(target)
            require(".log."+path.name.split(".")[-1]+"." in target.name,
                    "worker_event_log_alias_severity_mismatch")
            continue
        if path.is_file():
            if path.parent == log_directory:
                owned_log(path)
            files.append(path)
    return files


@_evidence_boundary
def validate_job(job, source_case, *, post_tune=False):
    fields = JOB_FIELDS | ({"post_tune"} if post_tune else set())
    kind = "timelearner_native_post_tune_job" if post_tune else "timelearner_native_calibration_job"
    require(type(job) is dict and set(job) == fields and job["kind"] == kind
            and type(job["schema_version"]) is int and job["schema_version"] in ((1, 2, 3) if post_tune else (1,)), "unknown_native_calibration_job")
    _digest(job)
    controls_v2 = post_tune and job["schema_version"] >= 2
    controls_v3 = post_tune and job["schema_version"] == 3
    probe_fields = {"weight_probe_threshold"} if controls_v3 else set()
    if controls_v2:
        require(type(job["post_tune"]) is dict and
                set(job["post_tune"]) == POST_TUNE_FIELDS | {"schema_version", "finalization"} | probe_fields and
                type(job["post_tune"]["schema_version"]) is int and job["post_tune"]["schema_version"] == job["schema_version"] and
                job["post_tune"]["finalization"] in {"calibrate", "keep_fixed_threshold"},
                "unknown_worker_post_tune_v2_specification")
    fixed = controls_v2 and job["post_tune"]["finalization"] == "keep_fixed_threshold"
    source = job["source_recognition"]
    audit_recognition_source(source, source_case)
    model = source["source_solo"]["configuration"]["model"]
    require(job["owner_class"] == "NNeuronTimeLearner"+("Branch" if model["branch"] else "")
            and job["implementation_id"] == source["implementation_id"], "worker_source_owner_mismatch")
    require(1 <= count(job["frequency_hz"]) <= 1000000000 and job["frequency_hz"] == model["frequency_hz"]
            and 1 <= count(job["maximum_model_ticks"]) <= 1000000000, "worker_clock_or_tick_budget_mismatch")
    declaration = job["specification"]
    require(type(declaration) is dict and set(declaration) == SPEC_FIELDS and
            all(type(declaration[k]) is str and declaration[k].strip() for k in SPEC_FIELDS-{"criterion"}),
            "unknown_worker_calibration_specification")
    criterion = declaration["criterion"]
    require(type(criterion) is dict and set(criterion) == {"anchor", "begin_offset", "end_offset", "reject_target_outside_window"}
            and criterion["anchor"] in ("onset", "last_stimulus") and
            type(criterion["reject_target_outside_window"]) is bool and number(criterion["begin_offset"]) >= 0 and
            (criterion["end_offset"] is None or number(criterion["end_offset"]) >= number(criterion["begin_offset"])),
            "invalid_worker_response_window")
    trials = job["trials"]
    require(type(trials) is list and 2 <= len(trials) <= 10000 and
            all(type(q) is dict and set(q) == REQUEST_FIELDS for q in trials), "unknown_worker_trial_design")
    design = [{**{k: q[k] for k in ("trial_id", "sample_id", "label", "pattern_isi", "reset_policy", "duration")},
               "presentation_index": i} for i, q in enumerate(trials)]
    full_criterion = {"id": "post_anchor_target_whole_window_foil_v1", **criterion}
    spec = {"kind": "timelearner_threshold_calibration_spec", "schema_version": 1,
            "calibration_id": declaration["attempt_id"], "protocol": declaration["protocol"],
            "data_partition_id": declaration["data_partition_id"], "source_recognition_sha256": source["sha256"],
            "source_model_revision": source["model_revision"], "coverage_policy": "per_trial_windows",
            "criterion": full_criterion, "trials": design, "thresholds": job["thresholds"],
            "maximum_candidates": job["maximum_candidates"], "selection_rule": RULE}
    spec["dataset_digest"] = calibration_dataset_digest("per_trial_windows", full_criterion, design)
    if fixed:
        require(job["thresholds"] == [] and count(job["maximum_candidates"]) == 0,
                "fixed_post_tune_has_unused_calibration_grid")
        number(source["neuron"]["metadata"]["calibration"]["threshold"])
        require(declaration["protocol"] in {"historical_same_matrix", "frozen_independent_calibration"},
                "unknown_worker_probe_protocol")
        validate_trial_design(design)
        # This is probe-design identity, not a fabricated threshold-calibration spec.
        spec = {"kind": "timelearner_fixed_weight_probe_design", "schema_version": 1,
                "source_recognition_sha256": source["sha256"], "source_model_revision": source["model_revision"],
                "coverage_policy": "per_trial_windows", "criterion": full_criterion, "trials": design,
                "protocol": declaration["protocol"], "data_partition_id": declaration["data_partition_id"]}
        identity = {"conditions_digest": sha(spec)}
    else:
        _, identity = _validate_spec(spec)
    require(len(job["thresholds"]) <= 256 and count(job["maximum_candidates"]) <= 256, "worker_grid_budget_limit")
    target = source["source_solo"]["protocol"]["pattern_hash"]
    samples = {}
    for q in trials:
        require(type(q["run_id"]) is str and bool(q["run_id"].strip()) and
                type(q["record_threshold_potential"]) is bool and 2 <= count(q["maximum_samples"]) <= 10000000 and
                len(q["pattern_isi"]) == len(source["recognition_inputs"]) and
                q["pattern_hash"] == sha(q["pattern_isi"]) and ((q["label"] == "target") == (q["pattern_hash"] == target)),
                "worker_trial_identity_or_shape_mismatch")
        ticks = number(q["duration"])*job["frequency_hz"]
        require(equal(ticks, round(ticks)) and ticks+1 <= q["maximum_samples"], "worker_trial_window_or_sample_budget")
        signature = (q["label"], q["pattern_hash"])
        require(samples.setdefault(q["sample_id"], signature) == signature, "worker_sample_collision")
    result = {"job_sha256": job["sha256"], "primary_source_checked": True, "effective_model_checked": False,
              "specification_sha256": sha(spec), "conditions_digest": identity["conditions_digest"]}
    if post_tune:
        p = job["post_tune"]
        require(source["kind"] == "timelearner_recognition_state" and source["conversion_spec"]["schema_version"] == 1,
                "post_tune_worker_requires_unmodified_base_recognition")
        require(type(p) is dict and set(p) == POST_TUNE_FIELDS | ({"schema_version", "finalization"} if controls_v2 else set()) | probe_fields and
                p["mode"] in {"off", "keep_done", "canon_rmin", "flat_last_r", "search_synthetic"} and
                p["metric"] in {"auto", "ltzone", "soma_sum"}, "unknown_worker_post_tune_specification")
        if controls_v3 and p["weight_probe_threshold"] is not None:
            number(p["weight_probe_threshold"])
        edit = p["mode"] in {"canon_rmin", "flat_last_r", "search_synthetic"}
        floor = p["mode"] in {"canon_rmin", "search_synthetic"}
        require((number(p["canonical_floor"]) > 0 if floor else number(p["canonical_floor"]) == 0) and
                (number(p["canonical_last"]) > 0 if edit else number(p["canonical_last"]) == 0),
                "unused_or_invalid_worker_post_tune_physics")
        bounds = p["resistance_bounds"]
        require(type(bounds) is list and len(bounds) == (len(source["recognition_inputs"]) if edit else 0) and
                all(type(b) is dict and set(b) == {"minimum", "maximum"} and
                    0 < number(b["minimum"]) <= number(b["maximum"]) for b in bounds), "invalid_worker_post_tune_bounds")
        require(1 <= count(p["search_passes"]) <= 128 and 1 <= count(p["maximum_candidates"]) <= 4096 and
                1 <= count(p["maximum_recorded_samples"]) <= 100000000 and number(p["minimum_positive_gap"]) >= 0,
                "invalid_worker_post_tune_budget")
        if p["metric"] == "ltzone" or (p["metric"] == "auto" and not model["branch"]):
            require(all(q["record_threshold_potential"] for q in trials), "post_tune_metric_samples_required")
        result["conditions_digest"] = sha({"grid_conditions_digest": identity["conditions_digest"], "post_tune": p,
                                           "maximum_model_ticks": job["maximum_model_ticks"]})
        result["post_tune_specification_sha256"] = sha(p)
    return result


@_evidence_boundary
def audit_execution(directory, job, source_case, *, post_tune=False):
    from .artifact_context import artifact_scope
    from contextlib import ExitStack
    with artifact_scope(directory) as artifacts, ExitStack() as stack:
        execution = load(Path(directory)/"execution.json")
        records = {record['path']: record for record in execution['artifacts']}
        proof_source = None
        if 'recording-objects/index.jsonl' in records:
            from .recording_proofs import ProofSource
            require('recording.nmrec' in records, 'worker_recording_container_missing')
            proof_source = stack.enter_context(ProofSource(directory, records['recording.nmrec'],
                records['recording-objects/index.jsonl'], maximum_index_bytes=1024**3,
                artifact_resolver=artifacts.resolver if artifacts is not None else None))
        return _audit_execution_in_scope(directory,job,source_case,post_tune=post_tune,proof_source=proof_source)


def _audit_execution_in_scope(directory,job,source_case,*,post_tune=False,proof_source=None):
    directory = Path(directory)
    execution = load(directory/"execution.json")
    fields = (EXECUTION_FIELDS-{"calibration_status"})|{"post_tune_status"} if post_tune else EXECUTION_FIELDS
    kind = "timelearner_native_post_tune_execution" if post_tune else "timelearner_native_calibration_execution"
    require(set(execution) == fields and execution["kind"] == kind
            and type(execution["schema_version"]) is int and execution["schema_version"] in ((1, 2) if post_tune else (1,)),
            "unknown_native_calibration_execution")
    _digest(execution)
    owned_phase = post_tune and execution["schema_version"] == 2
    auxiliary=set()
    if (directory/'recording-envelope.json').is_file():
        from .recording_audit import audit_recording_artifacts
        auxiliary=set(audit_recording_artifacts(directory,execution)['auxiliary_paths'])
    require(type(execution["artifacts"]) is list and len(execution["artifacts"])-len(auxiliary) == (4 if owned_phase else 3),
            "worker_artifact_closure_incomplete")
    records = {r["path"]: r for r in execution["artifacts"] if r['path'] not in auxiliary}
    require(set(records) == {"job.json", "model.json", "transaction.json"} | ({"phase-execution.json"} if owned_phase else set()) and
            all(records[name] == _record(directory/name, directory) for name in records), "worker_artifact_content_changed")
    require(load(directory/"job.json") == job and execution["job_sha256"] == job["sha256"] and
            execution["attempt_id"] == job["specification"]["attempt_id"] and
            execution["source_recognition_sha256"] == job["source_recognition"]["sha256"] and
            execution["frequency_hz"] == job["frequency_hz"] and execution["runtime_provenance_external"] is True and
            execution["evaluation_verdict"] is None, "worker_execution_scope_changed")
    ticks = count(execution["model_ticks"])
    require(ticks <= job["maximum_model_ticks"] and equal(number(execution["model_time_end"])-number(execution["model_time_begin"]),
            ticks/job["frequency_hz"]), "worker_model_clock_changed")
    phase_audit = None
    if owned_phase:
        from .owned_posttune_evidence import audit_owned_phase_execution
        phase_audit = audit_owned_phase_execution(load(directory/"phase-execution.json"), job["frequency_hz"],
            ticks=ticks, begin=execution["model_time_begin"], end=execution["model_time_end"])
    report, model = load(directory/"transaction.json"), load(directory/"model.json")
    if post_tune:
        from .posttune_transaction_evidence import audit_posttune_transaction
        audit = audit_posttune_transaction(report, source_case, proof_source=proof_source)
    else:
        audit = audit_native_calibration_transaction(report, source_case, proof_source=proof_source)
    maximum_field = "maximum_calibration_candidates" if post_tune else "maximum_candidates"
    declaration = report["confirmation_specification"] if post_tune else {key: report[key] for key in SPEC_FIELDS}
    require(report["source_recognition"] == job["source_recognition"] and report["thresholds"] == job["thresholds"] and
            report[maximum_field] == job["maximum_candidates"] and report["trials"] == job["trials"] and
            declaration == job["specification"], "worker_declared_design_changed")
    if post_tune:
        require({key: report[key] for key in POST_TUNE_FIELDS} ==
                {key: job["post_tune"][key] for key in POST_TUNE_FIELDS}, "worker_post_tune_conditions_changed")
        fixed = job["schema_version"] >= 2 and job["post_tune"]["finalization"] == "keep_fixed_threshold"
        explicit_probe = job["schema_version"] == 3 and job["post_tune"]["weight_probe_threshold"] is not None
        source_schema = report.get("source_report_schema") if report["schema_version"] == 4 else report["schema_version"]
        require(source_schema == (3 if explicit_probe else 2 if fixed else 1) and
                (not fixed or report["finalization"] == job["post_tune"]["finalization"]),
                "worker_post_tune_finalization_changed")
        if explicit_probe:
            require(report["weight_probe_threshold"] == job["post_tune"]["weight_probe_threshold"] and
                    report["finalization"] == job["post_tune"]["finalization"], "worker_weight_probe_physics_changed")
    require(execution["post_tune_status" if post_tune else "calibration_status"] == report["status"] and execution["transaction_sha256"] == report["sha256"] and
            execution["model_sha256"] == model["sha256"] and execution["model_revision"] == model["model_revision"],
            "worker_model_result_binding_changed")
    if report["status"] == "calibrated":
        require(model == report["calibrated_package"], "worker_committed_model_changed")
    elif post_tune and report["status"] == "weights_selected":
        require(model == report["selected_package"], "worker_selected_model_changed")
    elif report["source_restored"]:
        require(model == job["source_recognition"], "worker_restored_model_changed")
    require(execution["execution"] in {"completed", "cancelled", "model_tick_budget_exhausted"}, "unknown_worker_execution_status")
    require(execution["execution"] == "completed" or (report["status"] in {"cancelled", "recovery_required"} and
            (execution["execution"] != "model_tick_budget_exhausted" or ticks == job["maximum_model_ticks"])),
            "worker_interrupted_positive_claim")
    return {**({"owned_phase_audit": phase_audit} if owned_phase else {}), "execution_evidence_consistent": True, "full_grid_model_binding_verified": report["status"] == "calibrated",
            "transaction_audit": audit, "native_execution_verified": False, "evaluation_verdict": None}


@_evidence_boundary
def run_job(job_path, source_path, runtime_path, output, maximum_wall_seconds, *, post_tune=False, process_policy=None,recording_policy=None):
    job_path, source_path = Path(job_path).resolve(strict=True), Path(source_path).resolve(strict=True)
    job = load(job_path)
    if job.get('kind')=='timelearner_recorded_job':
        from .recording_policy import unwrap_job
        from .recording_run import CAPABILITIES
        job,supplied_policy=unwrap_job(job,CAPABILITIES)
        require(recording_policy is None or recording_policy==supplied_policy,'recording_conflicting_policy')
        recording_policy=supplied_policy
    preflight = validate_job(job, load_case(source_path), post_tune=post_tune)
    policy = validate_policy(process_policy, maximum_wall_seconds)
    runtime = load(Path(runtime_path).resolve(strict=True)); executable = verify_runtime(runtime)
    from .native_cli import inspect_native_cli
    cli = inspect_native_cli(runtime, ['posttune' if post_tune else 'calibrate'])
    recording_envelope=None
    if recording_policy is not None:
        from .recording_run import prepare
        recording_envelope=prepare(job,recording_policy,'posttune' if post_tune else 'calibrate',cli,
                                   contained=policy is not None,file_source=False)
    require(number(maximum_wall_seconds) > 0, "invalid_worker_wall_budget")
    output = Path(output).resolve();output.mkdir(parents=True, exist_ok=False)
    _write(output/"runtime-cli-interface.json", cli)
    inputs = output/"input";inputs.mkdir();primaries = inputs/"source"
    if (source_path.parent/'recording-envelope.json').is_file():
        from .recording_audit import copy_recorded_source
        copy_recorded_source(source_path,primaries)
    elif load(source_path).get('schema_version') in (5,6,7,8):
        from .native_pipeline_worker import _snapshot_source
        _snapshot_source(source_path, primaries)
    else:
        primaries.mkdir()
        stem = source_path.name.removesuffix("_learned_state.json")
        paths = [source_path, source_path.with_name(stem+"_learned_summary.json")]
        for path in sorted(source_path.parent.glob(stem+"_state_trial_*.json")):
            paths.extend((path, path.with_suffix(".csv")))
        for path in paths:
            require(not path.is_symlink() and path.is_file(), "worker_primary_missing_or_symlink")
            (primaries/path.name).write_bytes(path.read_bytes())
    source_case = load_case(primaries/source_path.name)
    require(validate_job(job, source_case, post_tune=post_tune) == preflight, "worker_source_changed_during_snapshot")
    _write(inputs/"job.json", job)
    native_job_path=inputs/'job.json'
    if recording_envelope is not None:
        native_job_path=inputs/'recorded-job.json';_write(native_job_path,recording_envelope)
    if policy is not None:
        _write(inputs/"process-policy.json", policy)
    executor = execute if policy is None else execute_native
    options = {} if policy is None else {"policy": policy}
    process = executor(runtime, ["--app-ini", str(Path(runtime["app_ini"]["path"]).resolve(strict=True)),
        "--timelearner-posttune" if post_tune else "--timelearner-calibrate", str(native_job_path), "--timelearner-output", str(output/"native")],
        executable.parent, output/"process", maximum_wall_seconds, **options)
    verify_runtime(runtime)
    require(process["execution"] != "completed" or process["runtime_provenance"] == "loaded_files_captured",
            "worker_loaded_runtime_provenance_missing")
    from .operational_diagnostics import permits_positive_audit
    auditable=process['execution']=='completed' and (recording_envelope is None or
        permits_positive_audit(output/'process',process.get('operational_diagnostics')))
    audit = audit_execution(output/"native", job, source_case, post_tune=post_tune) if auditable else None
    analysis_code = [{"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                     for p in sorted(Path(__file__).parent.glob("*.py"))]
    recording_record={}
    if recording_envelope is not None:
        from .recording_run import summary
        recording_record={'recording':summary(output/'native',job,recording_envelope,auditable=audit is not None)}
    result = {"kind": "timelearner_post_tune_run_manifest" if post_tune else "timelearner_calibration_run_manifest", **recording_record,
              "schema_version": 6 if recording_envelope is not None else 2 if policy is not None else 1,
              **({"process_policy": policy} if policy is not None else {}),
              "execution": process["execution"], "validity": "valid" if audit else "unverified_execution",
              "attempt_id": job["specification"]["attempt_id"], "job_sha256": job["sha256"],
              "source_package_path": (primaries/source_path.name).relative_to(output).as_posix(),
              "runtime_fingerprint": runtime["runtime_fingerprint"], "source_closure": runtime["source_closure"],
              "preflight": preflight, "analysis": audit, "analysis_code": analysis_code,
              "artifacts": [_record(p, output) for p in _artifact_files(output)],
              "independent_partition_verified": False, "evaluation_verdict": None}
    _write(output/"run-manifest.json", _signed(result))
    return result


@_evidence_boundary
def audit_run_manifest(path, *, post_tune=False):
    """Portable artifact audit; does not attest an arbitrary process record."""
    path = Path(path).resolve(strict=True);root = path.parent
    manifest = load(path);_digest(manifest)
    contained = type(manifest.get("schema_version")) is int and manifest["schema_version"] in (2,6)
    recorded=manifest.get('schema_version')==6
    require(set(manifest) == {"kind", "schema_version", "execution", "validity", "attempt_id", "job_sha256",
            "source_package_path", "runtime_fingerprint", "source_closure", "preflight", "analysis", "analysis_code",
            "artifacts", "independent_partition_verified", "evaluation_verdict", "sha256"} | ({"process_policy"} if contained else set()) | ({'recording'} if recorded else set()) and
            manifest["kind"] == ("timelearner_post_tune_run_manifest" if post_tune else "timelearner_calibration_run_manifest") and type(manifest["schema_version"]) is int and
            manifest["schema_version"] in (1, 2,6) and manifest["independent_partition_verified"] is False and
            manifest["evaluation_verdict"] is None, "unknown_calibration_run_manifest")
    records = manifest["artifacts"]
    require(type(records) is list and all(type(r) is dict and set(r) == {"path", "bytes", "sha256"} and
            type(r["path"]) is str and type(r["bytes"]) is int and r["bytes"] >= 0 and
            type(r["sha256"]) is str and len(r["sha256"]) == 64 for r in records), "unknown_worker_artifact_record")
    names = {r["path"] for r in records}
    require(len(names) == len(records) and names == {p.relative_to(root).as_posix() for p in _artifact_files(root)
            if p != path}, "worker_run_artifact_closure_changed")
    for record in records:
        relative = PurePosixPath(record["path"])
        require(not relative.is_absolute() and ".." not in relative.parts and "\\" not in record["path"],
                "worker_artifact_path_escape")
        actual = root/record["path"]
        require(actual.resolve(strict=True).is_relative_to(root) and _record(actual, root) == record,
                "worker_run_artifact_content_changed")
    require(type(manifest["source_package_path"]) is str and manifest["source_package_path"] in names and
            PurePosixPath(manifest["source_package_path"]).parent == PurePosixPath("input/source"),
            "worker_source_package_path_changed")
    job = load(root/"input/job.json");source_case = load_case(root/manifest["source_package_path"])
    native_job_relative='input/job.json';recording_envelope=None
    if recorded:
        from .recording_policy import unwrap_job
        from .recording_run import CAPABILITIES,prepare
        native_job_relative='input/recorded-job.json'
        require(native_job_relative in names,'recording_envelope_missing')
        recording_envelope=load(root/native_job_relative)
        inner,effective=unwrap_job(recording_envelope,CAPABILITIES)
        require(inner==job and prepare(job,effective,'posttune' if post_tune else 'calibrate',
            load(root/'runtime-cli-interface.json'),contained=True,file_source=False)==recording_envelope,
            'recording_calibration_envelope_changed')
    require(validate_job(job, source_case, post_tune=post_tune) == manifest["preflight"] and manifest["job_sha256"] == job["sha256"] and
            manifest["attempt_id"] == job["specification"]["attempt_id"], "worker_run_job_scope_changed")
    process, runtime = load(root/"process/result.json"), load(root/"process/runtime.json")
    from .runtime import digest_json, runtime_content_identity
    require(manifest["execution"] == process["execution"] and manifest["runtime_fingerprint"] ==
            process["runtime_fingerprint"] == runtime["runtime_fingerprint"] == digest_json(runtime_content_identity(runtime))
            and manifest["source_closure"] == runtime["source_closure"], "worker_run_runtime_scope_changed")
    if contained:
        policy = validate_policy(manifest["process_policy"])
        require(policy is not None and load(root/"input/process-policy.json") == policy, "worker_process_policy_changed")
        request = audit_contained_attempt(root/"process", runtime, policy, auditable=process["execution"] == "completed")
    else:
        request = load(root/"process/request.json")
    arguments = request["arguments"]
    require(type(arguments) is list and len(arguments) == (8 if contained else 6) and all(type(v) is str for v in arguments) and
            arguments[:6:2] == ["--app-ini", "--timelearner-posttune" if post_tune else "--timelearner-calibrate", "--timelearner-output"] and
            arguments[1] == runtime["app_ini"]["path"], "worker_run_process_arguments_changed")
    original_output = PurePosixPath(arguments[5])
    require(original_output.is_absolute() and original_output.name == "native" and
            PurePosixPath(arguments[3]) == original_output.parent/native_job_relative and
            request["working_directory"] == str(PurePosixPath(runtime["executable"]["path"]).parent) and
            number(request["maximum_wall_seconds"]) > 0 and request["model_time"] is None,
            "worker_run_process_scope_changed")
    if process["execution"] == "completed":
        owned = load(root/"process/owned-process.json")
        loaded = load_json(root/"process/loaded-files.json")
        expected_executable = {key: runtime["executable"][key] for key in ("path", "size", "sha256")}
        require(owned["executable"] == runtime["executable"]["path"] and
                owned["executable_sha256"] == runtime["executable"]["sha256"] and
                owned["runtime_fingerprint"] == runtime["runtime_fingerprint"] and count(owned["pid"]) > 0 and
                type(loaded) is list and expected_executable in loaded and process["returncode"] == 0 and
                process["ownership_scope"] == ("bound_cgroup" if contained else "launched_executable_only"), "worker_run_owned_runtime_changed")
    from .operational_diagnostics import permits_positive_audit
    auditable=process['execution']=='completed' and (not recorded or
        permits_positive_audit(root/'process',process.get('operational_diagnostics')))
    audit = audit_execution(root/"native", job, source_case, post_tune=post_tune) if auditable else None
    if recorded:
        from .recording_run import summary
        require(manifest['recording']==summary(root/'native',job,recording_envelope,auditable=audit is not None),
                'recording_manifest_changed')
    require(manifest["analysis"] == audit and manifest["validity"] == ("valid" if audit else "unverified_execution") and
            (not audit or process["runtime_provenance"] == "loaded_files_captured"), "worker_run_analysis_changed")
    return {"run_evidence_consistent": True, "full_grid_model_binding_verified": bool(audit and
            audit["full_grid_model_binding_verified"]), "native_execution_verified": False,
            "independent_partition_verified": False, "evaluation_verdict": None}
