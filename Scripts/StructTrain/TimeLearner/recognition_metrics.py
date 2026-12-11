"""Versioned label/ID based metrics over a declared complete frozen trial set.

Computes response criteria, not simulator execution/provenance or convergence.
Historical CSV scores remain separate; this format never rewrites their meaning.
"""
from collections import defaultdict
import copy
from pathlib import Path

from .model_identity import canonical_model_sha256
from .native_evidence import EvidenceError, after, count, equal, load, number, require
from .recognition_trial_evidence import _recognition_trial_batch
from .recognition_evidence import _physical

SPEC_FIELDS = {"kind", "schema_version", "run_id", "model_revision", "coverage_policy", "criterion", "trials"}
TRIAL_FIELDS = {"trial_id", "sample_id", "label", "pattern_hash", "reset_policy", "presentation_index", "duration", "observation"}
CRITERION_FIELDS = {"id", "anchor", "begin_offset", "end_offset", "reject_target_outside_window"}


def validate_response_criterion(criterion):
    """Shared declaration checks; actual window placement needs observations."""
    require(type(criterion) is dict and set(criterion) == CRITERION_FIELDS and
            criterion["id"] == "post_anchor_target_whole_window_foil_v1" and
            criterion["anchor"] in ("onset", "last_stimulus") and
            type(criterion["reject_target_outside_window"]) is bool, "unknown_response_criterion")
    start = number(criterion["begin_offset"])
    stop = None if criterion["end_offset"] is None else number(criterion["end_offset"])
    require(start >= 0 and (stop is None or stop >= start), "invalid_response_window")
    return start, stop


def _counts(rows):
    counts = {key: sum(row["classification"] == key for row in rows) for key in ("TP", "FP", "FN", "TN")}
    targets, foils = counts["TP"]+counts["FN"], counts["FP"]+counts["TN"]
    outside = sum(row["label"] == "target" and bool(row["early_spikes"] or row["late_spikes"]) for row in rows)
    return {**counts, "targets": targets, "foils": foils, "target_trials_with_outside_spikes": outside,
            "accuracy": (counts["TP"]+counts["TN"])/len(rows),
            "target_hit_rate": counts["TP"]/targets if targets else None,
            "foil_response_rate": counts["FP"]/foils if foils else None}


def _score_recognition(spec, observations, package, *, calibration_probe, diagnostic=False, partial_diagnostic=False,
                       physical_data=False, physical_archive=False, proof_source=None):
    try:
        require(type(package) is dict, "unsupported_evaluation_model_package")
        physical_only = physical_data or physical_archive
        require(not (physical_data and physical_archive) and
                (not physical_only or not (diagnostic or calibration_probe or partial_diagnostic)),
                "physical_data_is_a_distinct_evaluation_role")
        candidate = package.get("kind") == "timelearner_recognition_threshold_candidate"
        diagnostic_candidate = diagnostic and package.get("kind") == "timelearner_diagnostic_threshold_candidate"
        calibrated = package.get("kind") == "timelearner_calibrated_recognition_state"
        require(candidate is calibration_probe, "threshold_candidates_require_explicit_calibration_scoring")
        calibrated_audit = None
        if calibrated:
            from .calibrated_evidence import audit_calibrated_state
            calibrated_audit = audit_calibrated_state(package, proof_source=proof_source)
        physical_package = package["source_candidate"] if calibrated else package
        context = physical_package["source_recognition"] if candidate or calibrated or diagnostic_candidate else package
        extra = {"data_only", "source_boundary"} if physical_only else {"diagnostic_only", "source_stopped_sha256", "training_outcome"} if diagnostic else set()
        kind = "timelearner_physical_archive_evaluation_spec" if physical_archive else "timelearner_physical_model_data_evaluation_spec" if physical_data else "timelearner_diagnostic_recognition_evaluation_spec" if diagnostic else "timelearner_recognition_evaluation_spec"
        require(set(spec) == SPEC_FIELDS | extra and spec["kind"] == kind
                and type(spec["schema_version"]) is int and spec["schema_version"] == 1, "unknown_evaluation_spec")
        require(type(spec["run_id"]) is str and bool(spec["run_id"]) and spec["model_revision"] == package["model_revision"],
                "evaluation_model_or_run_mismatch")
        if calibrated:
            calibration_runs = {o["run_id"] for phase in ("search", "confirmation")
                                for o in package["calibration_proof"][phase]["observations"]}
            require(spec["run_id"] not in calibration_runs, "frozen_evaluation_reuses_calibration_run")
        require(spec["coverage_policy"] in ("per_trial_windows", "continuous_native_stream"), "unknown_evaluation_coverage")
        source = package if physical_only else context["source_solo"]
        if physical_only:
            require(package.get("kind") == ("timelearner_physical_archive_data" if physical_archive else "timelearner_physical_model_data") and spec["data_only"] is True
                    and spec["source_boundary"] == package["source_boundary"], "physical_data_evaluation_source_mismatch")
        elif diagnostic:
            from .stopped_evidence import OUTCOMES
            require(source["kind"] == "timelearner_stopped_state" and source["state_kind"] == "diagnostic"
                    and source["certificate"] is None and source["training_outcome"] in OUTCOMES
                    and spec["diagnostic_only"] is True and spec["source_stopped_sha256"] == source["sha256"]
                    and spec["training_outcome"] == source["training_outcome"], "unsupported_diagnostic_evaluation_source")
        else:
            require(source["kind"] == "timelearner_completed_state" and source["state_kind"] == "learned_solo"
                and source["dynamic_checkpoint"] is False and type(source["certificate"]) is dict
                and source["training_outcome"] in ("exact", "search_unresolved"), "unsupported_evaluation_source_state")
        criterion = spec["criterion"]
        start, stop = validate_response_criterion(criterion)
        require(type(spec["trials"]) is list and len(spec["trials"]) >= 2, "incomplete_evaluation_design")
        expected, positions, samples = {}, set(), {}
        target_hash = canonical_model_sha256(source["configuration"]["model"]["initial_isi"])
        for trial in spec["trials"]:
            require(type(trial) is dict and set(trial) == TRIAL_FIELDS, "unknown_expected_trial_fields")
            for key in ("trial_id", "sample_id", "pattern_hash", "observation"):
                require(type(trial[key]) is str and bool(trial[key]), "invalid_expected_trial_identity")
            require(trial["trial_id"] not in expected and trial["label"] in ("target", "foil")
                    and trial["reset_policy"] in ("reset_per_trial", "preserve_neuron_dynamics"), "invalid_or_duplicate_expected_trial")
            require((trial["label"] == "target") == (trial["pattern_hash"] == target_hash), "target_label_pattern_mismatch")
            position = count(trial["presentation_index"])
            require(position not in positions and number(trial["duration"]) > 0, "invalid_evaluation_position_or_duration")
            positions.add(position);expected[trial["trial_id"]] = trial
            signature = trial["label"], trial["pattern_hash"]
            require(trial["sample_id"] not in samples or samples[trial["sample_id"]] == signature, "sample_id_collision")
            samples[trial["sample_id"]] = signature
        require(positions == set(range(len(expected))) and {t["label"] for t in expected.values()} == {"target", "foil"},
                "incomplete_evaluation_positions_or_labels")
        actual, audits = {}, {}
        # Audit the fixed package once. Each observation still receives all
        # native grid/event/frozen/shape checks; the scope also rejects mutation
        # of the original package before any result can leave this loop.
        with _recognition_trial_batch(physical_package, diagnostic=diagnostic, physical_data=physical_data,
                                      physical_archive=physical_archive) as audit_trial:
            for observation in observations:
                audit = audit_trial(observation)
                trial_id = audit["trial_id"]
                require(audit["run_id"] == spec["run_id"] and trial_id in expected and trial_id not in actual,
                        "unexpected_or_duplicate_evaluation_trial")
                wanted = expected[trial_id]
                require(all(observation[key] == wanted[key] for key in ("sample_id", "label", "pattern_hash", "reset_policy")),
                        "evaluation_trial_metadata_mismatch")
                if observation["armed"]:
                    require(equal(observation["end"], number(observation["begin"])+number(wanted["duration"])),
                            "evaluation_trial_duration_mismatch")
                actual[trial_id], audits[trial_id] = observation, audit
        require((diagnostic and partial_diagnostic) or set(actual) == set(expected), "missing_evaluation_trial")
        invalid = sorted((set(expected)-set(actual)) | {key for key, audit in audits.items() if not audit["valid_observation"]})
        calibration = package["neuron"]["metadata"]["calibration"]
        if not physical_only and not candidate and not diagnostic_candidate and not calibrated:
            require(calibration["status"] == "fixed" and calibration["protocol"] == "fixed-inherited-from-solo"
                    and calibration["source_solo_sha256"] == source["sha256"], "unsupported_evaluation_calibration_claim")
        zones = [node for node in package["neuron"]["graph"]["identity"]["model"]["nodes"]
                 if node["path"] == calibration["ltzone_path"]]
        require(len(zones) == 1 and _physical(zones[0], "Threshold") == number(calibration["threshold"]),
                "evaluation_effective_threshold_mismatch")
        # File locations and row order are not the semantic identity of the spec.
        semantic = {**spec, "trials": [{key: t[key] for key in t if key != "observation"}
                                       for t in sorted(expected.values(), key=lambda t: t["trial_id"])]}
        result = {"schema_version": 1, "criterion": copy.deepcopy(criterion), "evaluation_spec_digest": canonical_model_sha256(semantic),
                  "coverage_policy": spec["coverage_policy"], "run_id": spec["run_id"], "model_revision": spec["model_revision"],
                  "declared_training_outcome": None if physical_only else source["training_outcome"], "source_training_evidence_checked": False,
                  "calibration": copy.deepcopy(calibration), "effective_threshold": _physical(zones[0], "Threshold"), "native_execution_verified": False,
                  "evaluation_verdict": None, "invalid_trial_ids": invalid}
        if candidate:
            result["calibration_probe"] = True
        if physical_only:
            result.update(data_only=True, source_boundary=copy.deepcopy(package["source_boundary"]),
                          training_completed=None, training_certificate_present=False,
                          calibration_evidence_checked=False, calibration_confirmed=False)
        if diagnostic:
            result.update(diagnostic_only=True, training_completed=False, training_certificate_present=False)
            if diagnostic_candidate:
                result.update(diagnostic_threshold_experiment=True, calibration_performed=False)
        if calibrated:
            result.update(calibration_evidence_checked=calibrated_audit["calibration_evidence_consistent"],
                          calibration_proof_sha256=package["calibration_proof"]["sha256"],
                          statistical_independence_verified=False, evaluation_partition_verified=False)
        if invalid:
            return {**result, "validity": "invalid", "reason": "invalid_or_censored_trial", "pooled_counts": None,
                    "by_reset_policy": {}, "trials": []}
        ordered = sorted(expected.values(), key=lambda t: t["presentation_index"])
        rows, previous = [], None
        for wanted in ordered:
            observation = actual[wanted["trial_id"]]
            if previous is not None:
                require(after(observation["begin"], previous["end"]), "overlapping_or_reordered_evaluation_windows")
                if spec["coverage_policy"] == "continuous_native_stream":
                    require(equal(observation["frequency_hz"], previous["frequency_hz"]) and
                            equal(observation["begin"], number(previous["end"])+1/number(previous["frequency_hz"])),
                            "unobserved_continuous_stream_gap")
            previous = observation
            anchor = observation["stimulus_times"][0 if criterion["anchor"] == "onset" else -1]
            begin = number(anchor)+start
            end = number(observation["end"]) if stop is None else number(anchor)+stop
            require(not after(begin, end) and not after(end, observation["end"]), "response_window_outside_observation")
            early = [t for t in observation["spike_times"] if after(begin, t)]
            late = [t for t in observation["spike_times"] if after(t, end)]
            hits = [t for t in observation["spike_times"] if not after(begin, t) and not after(t, end)]
            target = wanted["label"] == "target"
            classification = ("TP" if hits else "FN") if target else ("FP" if observation["spike_times"] else "TN")
            rows.append({"trial_id": wanted["trial_id"], "sample_id": wanted["sample_id"], "label": wanted["label"],
                         "presentation_index": wanted["presentation_index"], "reset_policy": wanted["reset_policy"],
                         "response_begin": begin, "response_end": end, "spike_count": observation["spike_count"],
                         "window_spikes": hits, "early_spikes": early, "late_spikes": late, "classification": classification})
        groups = defaultdict(list)
        for row in rows:
            groups[row["reset_policy"]].append(row)
        metrics = {}
        for policy, items in groups.items():
            counts = _counts(items)
            supported = bool(counts["targets"] and counts["foils"])
            satisfied = (counts["FN"] == counts["FP"] == 0 and
                         (not criterion["reject_target_outside_window"] or counts["target_trials_with_outside_spikes"] == 0))
            metrics[policy] = {**counts, "criterion_satisfied": satisfied if supported else None,
                               "criterion_assessed": supported}
        return {**result, "validity": "valid", "reason": "complete_declared_evaluation",
                "pooled_counts": _counts(rows), "by_reset_policy": dict(metrics), "trials": rows}
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as error:
        raise EvidenceError("malformed_recognition_evaluation:" + str(error)) from error


def score_recognition_evaluation(spec, observations, package, *, proof_source=None):
    """Frozen evaluation; unconfirmed threshold candidates are rejected."""
    return _score_recognition(spec, observations, package, calibration_probe=False, proof_source=proof_source)


def score_physical_model_data_evaluation(spec, observations, package):
    """Whole-window response counts; no source-training/calibration authority."""
    return _score_recognition(spec, observations, package, calibration_probe=False, physical_data=True)


def score_physical_archive_evaluation(spec, observations, package):
    """The same strict observed-event criterion for full legacy/native graphs.

    Audits the complete physical archive and permitted edits, never a fabricated
    native training package. Native import/execution and calibration provenance
    still require separate evidence.
    """
    return _score_recognition(spec, observations, package, calibration_probe=False, physical_archive=True)


def score_diagnostic_recognition_evaluation(spec, observations, package, source_case):
    """Measured responses of stopped Train, never evidence of completed learning."""
    from .diagnostic_recognition_evidence import audit_diagnostic_recognition
    proof = audit_diagnostic_recognition(package, source_case)
    result = _score_recognition(spec, observations, package, calibration_probe=False, diagnostic=True)
    return {**result, "source_training_evidence_checked": True, "source_diagnostic_audit": proof,
            "evaluation_verdict": None}


def score_partial_diagnostic_evaluation(spec, observations, package, source_case):
    """Explicit missing-observation diagnostics; incomplete data never get counts."""
    from .diagnostic_recognition_evidence import audit_diagnostic_recognition
    proof = audit_diagnostic_recognition(package, source_case)
    result = _score_recognition(spec, observations, package, calibration_probe=False,
                               diagnostic=True, partial_diagnostic=True)
    return {**result, "source_training_evidence_checked": True, "source_diagnostic_audit": proof,
            "evaluation_verdict": None}


def score_threshold_candidate(spec, observations, package):
    """Same complete label/ID/window criterion, explicitly for calibration data.

    A measured criterion match is not selection, confirmation or calibration.
    """
    return _score_recognition(spec, observations, package, calibration_probe=True)


def _load_evaluation(path: Path, *, diagnostic=False, missing=None, physical_data=False, proof_source=None):
    from .artifact_context import artifact_scope
    with artifact_scope(path):
        return _load_evaluation_in_scope(path,diagnostic=diagnostic,missing=missing,physical_data=physical_data,proof_source=proof_source)


def _load_evaluation_in_scope(path,*,diagnostic=False,missing=None,physical_data=False,proof_source=None):
    spec = load(path)
    extra = {"data_only", "source_boundary"} if physical_data else {"diagnostic_only", "source_stopped_sha256", "training_outcome"} if diagnostic else set()
    kind = "timelearner_physical_model_data_evaluation_spec" if physical_data else "timelearner_diagnostic_recognition_evaluation_spec" if diagnostic else "timelearner_recognition_evaluation_spec"
    require(not (diagnostic and physical_data) and set(spec) == SPEC_FIELDS | extra and spec.get("kind") == kind
            and type(spec.get("schema_version")) is int and spec["schema_version"] == 1
            and type(spec.get("trials")) is list, "unknown_evaluation_spec")
    from .artifact_context import _logical_path
    root = _logical_path(path).parent
    observations = []
    verified_recordings = {}
    for trial in spec.get("trials", []):
        require(type(trial) is dict, "invalid_evaluation_trial")
        relative = trial.get("observation")
        require(type(relative) is str and relative and "\\" not in relative and ":" not in relative
                and not Path(relative).is_absolute() and ".." not in Path(relative).parts, "invalid_evaluation_artifact_path")
        actual = (root/relative).resolve()
        require(actual.is_relative_to(root), "evaluation_artifact_outside_root")
        from .artifact_context import artifact_exists
        if diagnostic and missing is not None and not artifact_exists(actual):
            missing.append(trial["trial_id"])
            continue
        from .recording_observations import load_recorded_observation
        observations.append(load_recorded_observation(actual, verified=verified_recordings,
                            proof_source=proof_source, request_duration=trial.get('duration')))
    return spec, observations


def load_evaluation(path: Path, *, proof_source=None):
    return _load_evaluation(path, proof_source=proof_source)


def load_physical_model_data_evaluation(path: Path):
    return _load_evaluation(path, physical_data=True)


def load_diagnostic_evaluation(path: Path):
    return _load_evaluation(path, diagnostic=True)


def load_partial_diagnostic_evaluation(path: Path):
    """Retain the declared design while listing genuinely absent trial files."""
    missing = []
    spec, observations = _load_evaluation(path, diagnostic=True, missing=missing)
    return spec, observations, missing
