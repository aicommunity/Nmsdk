"""Audit recognition conversion, its solo proof and declared frozen transport.

This checks data consistency, not the authenticity of an arbitrary file or
recognition selectivity. Native XML import remains a separate component check.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import struct
from pathlib import Path

from .learned_evidence import audit_learned_state, load_case as load_solo
from .model_identity import canonical_model_sha256
from .native_evidence import EvidenceError, after, count, equal, load, number, require

AUDITOR_VERSION = 3


def audit_recognition_images(definitions: list, source_definitions: list) -> dict:
    """Compare storage physics across native XML encodings, without importing it.

    Match ModelArchive::ModelImageDefinitionsFingerprint. Compiler RTTI names
    and diagnostic defaults in XML are not physical identities. Both sets still
    need valid XML/content hashes, semantic identities and dependency closure.
    Native PrepareModelArchive separately loads every supplied definition and
    checks its effective identity; this DATA comparison never substitutes for it.
    """
    from .capacitance_evidence import _images

    actual, source = _images(definitions), _images(source_definitions)
    require(actual == source, "recognition_images_changed")
    originals = {item["name"]: item for item in source_definitions}
    for item in definitions:
        original = originals[item["name"]]
        # Preserve the complete declared snapshot boundary, not only the model
        # subset used by the common storage fingerprint. Dependency arrays may
        # have a different order; _images has checked their exact derived set.
        snapshot = {k: v for k, v in item["snapshot"].items() if k not in {"native_xml", "native_xml_sha256"}}
        expected = {k: v for k, v in original["snapshot"].items() if k not in {"native_xml", "native_xml_sha256"}}
        require(snapshot == expected, "recognition_image_snapshot_changed")
    return {"comparison": "validated-semantic-storage-images-v1", "definitions": len(actual),
            "storage_images_sha256": canonical_model_sha256(actual),
            "xml_documents_byte_equal": all(item["snapshot"]["native_xml"] == originals[item["name"]]["snapshot"]["native_xml"]
                                            for item in definitions),
            "native_xml_reconstruction_verified": False}


def _digest(envelope: dict) -> None:
    require(envelope["sha256"] == canonical_model_sha256({k: v for k, v in envelope.items() if k != "sha256"}),
            "recognition_digest_mismatch")


def _physical(node: dict, name: str) -> float:
    prop = node["parameters"][name]
    require(prop["binding"] is False and prop["data"]["type"] == "binary64", "unsupported_recognition_physics")
    bits = bytes.fromhex(prop["data"]["value"])
    require(len(bits) == 8, "invalid_recognition_binary64")
    return number(struct.unpack(">d", bits)[0])


def _derive_post_tune(spec: dict, expected_model: dict, parameters: list, declaration: dict) -> tuple:
    require(set(spec) == {"mode", "source_model_revision", "canonical_floor", "canonical_last",
                          "requested_resistances", "resistance_bounds"}, "unknown_post_tune_spec")
    mode = spec["mode"]
    require(mode in {"off", "keep_done", "canon_rmin", "flat_last_r", "search_synthetic_candidate"}, "unknown_post_tune_mode")
    revision = canonical_model_sha256(expected_model)
    require(spec["source_model_revision"] == revision, "post_tune_source_revision_mismatch")
    floor, last = number(spec["canonical_floor"]), number(spec["canonical_last"])
    require((floor > 0 if mode == "canon_rmin" else floor == 0) and
            (last > 0 if mode in {"canon_rmin", "flat_last_r"} else last == 0), "invalid_post_tune_canonical_values")
    n = len(parameters)
    requested, bounds = spec["requested_resistances"], spec["resistance_bounds"]
    require(isinstance(requested, list) and isinstance(bounds, list), "invalid_post_tune_vectors")
    require(len(requested) == (n if mode == "search_synthetic_candidate" else 0), "invalid_post_tune_request_dimension")
    edit = mode not in {"off", "keep_done"}
    require(len(bounds) == (n if edit else 0), "invalid_post_tune_bounds_dimension")
    nodes = {node["path"]: node for node in expected_model["nodes"]}
    banks, decisions, result = {}, [], []
    for i, p in enumerate(parameters):
        previous = number(p["resistance"])
        value = (last if i + 1 == n else floor) if mode == "canon_rmin" else (
            last if mode == "flat_last_r" else number(requested[i]) if mode == "search_synthetic_candidate" else previous)
        require(value > 0, "invalid_post_tune_request")
        root = f"$.Dendrite{1 if declaration['branch'] else i + 1}_{count(p['length'])}"
        low = high = previous
        if edit:
            require(set(bounds[i]) == {"minimum", "maximum"}, "unknown_post_tune_bounds")
            declared_low, declared_high = number(bounds[i]["minimum"]), number(bounds[i]["maximum"])
            ratio, native_floor = number(declaration["maximum_resistance_ratio"]), number(declaration["configured_minimum_resistance"])
            rm = _physical(nodes[root + ".ExcChannel"], "RestingResistance")
            require(0 < declared_low <= declared_high and ratio >= 1 and native_floor >= 0 and rm > 0, "invalid_post_tune_bounds")
            low, high = max(declared_low, rm / ratio, native_floor), min(declared_high, rm * ratio)
            require(0 < low <= high, "empty_post_tune_bounds")
        applied = max(low, min(high, value))
        decisions.append({"input_index": i, "previous_resistance": previous, "requested_resistance": value,
                          "minimum_resistance": low, "maximum_resistance": high, "applied_resistance": applied, "clipped": applied != value})
        result.append({**p, "resistance": applied})
        for k in range(1, count(p["synapses"]) + 1):
            path = root + ".ExcSynapse" + str(k)
            require(path not in banks or banks[path] == applied, "shared_post_tune_bank_conflict")
            banks[path] = applied
            nodes[path]["parameters"]["Resistance"]["data"]["value"] = struct.pack(">d", applied).hex()
    expected = {"mode": mode, "source_model_revision": revision, "decisions": decisions,
                "selection_status": "candidate_unmeasured", "calibration_status": "unconfirmed"}
    return result, expected


def _audit_post_tune(spec: dict, record: dict, expected_model: dict, parameters: list, declaration: dict) -> list:
    result, expected = _derive_post_tune(spec, expected_model, parameters, declaration)
    require(record == expected and all(type(d["clipped"]) is bool and type(d["input_index"]) is int
                                     for d in record["decisions"]), "post_tune_record_not_derived")
    return result


def _audit_derivation(package: dict, source_case: tuple, *, diagnostic=False) -> dict:
    require(set(package) == {"kind", "schema_version", "dynamic_checkpoint", "state_kind", "implementation_id",
                            "source_solo", "conversion_spec", "conversion_record", "recognition_inputs", "model_revision",
                            "recognition_certificate", "dataset", "neuron", "sha256"}, "recognition_field_set_mismatch")
    require(package["kind"] == ("timelearner_diagnostic_recognition_state" if diagnostic else "timelearner_recognition_state") and type(package["schema_version"]) is int
            and package["schema_version"] == 1 and package["state_kind"] == ("diagnostic_recognition" if diagnostic else "recognition")
            and package["dynamic_checkpoint"] is False and package["recognition_certificate"] is None,
            "unsupported_recognition_claim")
    _digest(package)
    source, summary, _, _ = source_case
    if diagnostic:
        from .stopped_evidence import audit_stopped_state
        source_audit = audit_stopped_state(*source_case)
    else:
        source_audit = audit_learned_state(*source_case)
        # The general learned DATA reader also accepts stopped composite
        # exports for inspection. Ordinary recognition must not promote them.
        require(source.get('kind') == 'timelearner_completed_state' and
                source.get('state_kind') == 'learned_solo', 'recognition_requires_completed_solo')
    require(isinstance(package["implementation_id"], str) and bool(package["implementation_id"].strip()), "missing_recognition_implementation")
    require(package["source_solo"] == source and package["implementation_id"] == source["implementation_id"]
            and package["dataset"] == source["dataset"], "recognition_source_mismatch")
    archive = package["neuron"]
    require(archive.get("kind") == "timelearner_model_archive" and type(archive.get("schema_version")) is int
            and archive["schema_version"] == 2, "unknown_recognition_archive_schema")
    _digest(archive)
    model = archive["graph"]["identity"]["model"]
    require(type(model.get("schema_version")) is int and model["schema_version"] == 2, "unknown_recognition_graph_schema")
    require(canonical_model_sha256(model) == package["model_revision"] == archive["graph"]["identity"]["sha256"],
            "recognition_model_digest_mismatch")
    graph = archive["graph"]
    require(hashlib.sha256(graph["native_xml"].encode("utf-8")).hexdigest() == graph["native_xml_sha256"],
            "recognition_xml_digest_mismatch")
    image_audit = audit_recognition_images(archive["class_definitions"], source["neuron"]["class_definitions"])
    conversion = package["conversion_spec"]
    require(type(conversion.get("schema_version")) is int and conversion["schema_version"] in {1, 2}, "unknown_conversion_spec")
    post = conversion["schema_version"] == 2
    require(set(conversion) == ({"schema_version", "mode", "resistance_bounds", "post_tune"} if post else
                               {"schema_version", "mode", "resistance_bounds"}), "unknown_conversion_spec")
    mode = conversion["mode"]
    require(mode in {"identity", "historical_branch_n1_v1"}, "unknown_conversion_mode")
    params = source["trained_inputs"]
    n = len(params)
    declaration = source["configuration"]["model"]
    require(type(declaration["branch"]) is bool and n > 0, "invalid_conversion_topology")
    factors = [1.] * n
    bounds = conversion["resistance_bounds"]
    if mode == "identity":
        require(bounds == [], "identity_has_unused_bounds")
    else:
        require(declaration["branch"] and declaration["normalization"] == "N1" and len(bounds) == n,
                "unsupported_historical_conversion")
        proof_source=source['historical_state'] if source.get('schema_version')==8 else source
        if proof_source.get('schema_version') in (5,6,7):
            from .composite_certificate_evidence import reference_amplitudes
            require(proof_source['reference_complete'] is True, 'composite_conversion_requires_complete_references')
            refs = reference_amplitudes(proof_source)
            amplitudes = [refs[item['id']] for item in source['protocol']['inputs']]
        elif diagnostic:
            require(proof_source["reference_complete"] is True, "diagnostic_conversion_requires_complete_references")
            amplitudes = [number(v) for v in source["neuron"]["metadata"]["training"]["captured_per_input"]]
            require(len(amplitudes) == n, "diagnostic_conversion_reference_dimension")
        else:
            proof_summary=summary['historical_summary'] if source.get('schema_version')==8 else summary
            refs = {item["input_id"]: number(item["raw_potential"]) for item in proof_summary["references"]}
            amplitudes = [refs[item["id"]] for item in source["protocol"]["inputs"]]
        if n > 1:
            require(all(value > 0 for value in amplitudes), "nonpositive_conversion_reference")
            mean = 0.
            for value in amplitudes[:-1]:
                mean += value / (n - 1)
            require(math.isfinite(mean) and mean > 0, "invalid_conversion_mean")
            factors = [number(n * (value / mean)) for value in amplitudes]
    original_model = source["neuron"]["graph"]["identity"]["model"]
    require(type(original_model.get("schema_version")) is int and original_model["schema_version"] == 2,
            "unknown_source_graph_schema")
    expected_model = copy.deepcopy(original_model)
    nodes = {node["path"]: node for node in expected_model["nodes"]}
    original_nodes = {node["path"]: node for node in original_model["nodes"]}
    require(len(nodes) == len(expected_model["nodes"]), "duplicate_recognition_node")
    decisions = package["conversion_record"]["decisions"]
    require(len(decisions) == n and len(package["recognition_inputs"]) == n, "conversion_dimension_mismatch")
    banks: dict[str, float] = {}
    expected_parameters = []
    for i, p in enumerate(params):
        root = f"$.Dendrite{1 if declaration['branch'] else i + 1}_{count(p['length'])}"
        original, factor = number(p["resistance"]), number(factors[i])
        require(original > 0 and factor > 0, "invalid_conversion_resistance")
        requested = number(original * factor)
        low = high = applied = original
        if mode != "identity":
            require(set(bounds[i]) == {"minimum", "maximum"}, "unknown_conversion_bounds")
            declared_low, declared_high = number(bounds[i]["minimum"]), number(bounds[i]["maximum"])
            ratio = number(declaration["maximum_resistance_ratio"])
            floor = number(declaration["configured_minimum_resistance"])
            rm = _physical(nodes[root + ".ExcChannel"], "RestingResistance")
            require(0 < declared_low <= declared_high and ratio >= 1 and floor >= 0 and rm > 0, "invalid_conversion_bounds")
            low, high = max(declared_low, rm / ratio, floor), min(declared_high, rm * ratio)
            require(0 < low <= high and (n > 1 or low <= original <= high), "empty_conversion_bounds")
            applied = max(low, min(high, requested))
        expected = {"input_index": i, "original_resistance": original, "factor": factor,
                    "requested_resistance": requested, "minimum_resistance": low, "maximum_resistance": high,
                    "applied_resistance": applied, "clipped": applied != requested}
        d = decisions[i]
        require(set(d) == set(expected) and count(d["input_index"]) == i and
                type(d["clipped"]) is bool and d["clipped"] is expected["clipped"] and
                all(equal(d[key], value) for key, value in expected.items() if key not in {"clipped", "input_index"}),
                "conversion_decision_not_derived_from_solo")
        expected_parameters.append({**p, "resistance": applied})
        for k in range(1, count(p["synapses"]) + 1):
            path = root + ".ExcSynapse" + str(k)
            require(path not in banks or banks[path] == applied, "conflicting_shared_recognition_bank")
            banks[path] = applied
            require(_physical(original_nodes[path], "Resistance") == original, "source_bank_readback_mismatch")
            nodes[path]["parameters"]["Resistance"]["data"]["value"] = struct.pack(">d", applied).hex()
    original_edges = original_model["bindings"]
    activated = []
    for path in sorted(banks):
        target = path + ":Input"
        existing = [edge for edge in original_edges if edge["target"] == target]
        wanted = {"kind": "stimulus_port", "slot": "0", "source": "burst", "target": target}
        require(not existing or existing == [wanted], "conversion_replaces_unowned_binding")
        if not existing:
            activated.append(path.removeprefix("$."))
            require([edge for edge in model["bindings"] if edge["target"] == target] == [wanted], "missing_activated_input")
    added_targets = {"$." + path + ":Input" for path in activated}
    require([edge for edge in model["bindings"] if edge["target"] not in added_targets] == original_edges,
            "conversion_changed_other_bindings")
    expected_model["bindings"] = model["bindings"]
    if post:
        expected_parameters = _audit_post_tune(conversion["post_tune"], package["conversion_record"]["post_tune"],
                                              expected_model, expected_parameters, declaration)
    require(package["recognition_inputs"] == expected_parameters, "recognition_parameter_mismatch")
    require(expected_model == model, "conversion_changed_other_physics_or_structure")
    record = package["conversion_record"]
    record_keys = {"schema_version", "algorithm", "source_solo_sha256", "source_solo_identity", "result_identity",
                   "decisions", "activated_synapses", "inhibition_policy"}
    require(set(record) == (record_keys | {"post_tune"} if post else record_keys) and
            type(record["schema_version"]) is int and record["schema_version"] == (2 if post else 1) and
            record["algorithm"] == mode and record["source_solo_sha256"] == source["sha256"] and
            record["source_solo_identity"] == source["model_revision"] and record["result_identity"] == package["model_revision"] and
            record["activated_synapses"] == activated and record["inhibition_policy"] == "preserve_source", "conversion_record_mismatch")
    metadata = copy.deepcopy(source["neuron"]["metadata"])
    metadata["state_kind"], metadata["recognition_schema_version"] = ("diagnostic_recognition" if diagnostic else "recognition"), 1
    metadata["training"]["scope"] = "source_solo"
    metadata["calibration"]["protocol"] = "fixed-inherited-from-solo"
    metadata["calibration"]["source_solo_sha256"] = source["sha256"]
    metadata["conversion"] = {"mode": "parallel", "source_solo_identity": source["model_revision"],
                              "source_solo_sha256": source["sha256"], "factors": factors, "record": record}
    metadata["recognition_verification"] = {"status": "unverified", "model_identity": package["model_revision"], "certificate": None}
    require(type(archive["metadata"]["recognition_schema_version"]) is int and
            all(number(value) > 0 for value in archive["metadata"]["conversion"]["factors"]), "invalid_recognition_metadata_types")
    require(metadata == archive["metadata"], "recognition_certificate_or_calibration_scope_mismatch")
    return {"auditor_version": AUDITOR_VERSION, "conversion_math_verified": True, "source_audit": source_audit,
            "other_physics_preserved": True, "storage_images": image_audit, "native_import_verified": False,
            "evaluation_verdict": None}


def _audit(package: dict, source_case: tuple, spec: dict, observation: dict, trace: Path) -> dict:
    derived = _audit_derivation(package, source_case)
    frozen = audit_frozen_transport(package, source_case[0], spec, observation, trace)
    return {**derived, "frozen_transport": frozen}


def audit_recognition_derivation(package: dict, source_case: tuple) -> dict:
    """Conversion mathematics and actual solo proof, without a transport claim."""
    try:
        return _audit_derivation(package, source_case)
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError, IndexError, OverflowError, struct.error) as error:
        raise EvidenceError("malformed_recognition_derivation:" + str(error)) from error


def audit_frozen_transport(package: dict, source: dict, spec: dict, observation: dict, trace: Path) -> dict:
    require(spec.get("kind") == "native_recognition_frozen_probe" and type(spec.get("schema_version")) is int
            and spec["schema_version"] == 1 and observation.get("kind") == "native_recognition_roundtrip_observation"
            and type(observation.get("schema_version")) is int and observation["schema_version"] == 1,
            "unknown_frozen_transport_schema")
    require(spec["measurement"] == "paired_soma_transport" and spec["record_spikes"] is False and
            observation["scientific_verdict"] is None and observation["complete"] is True, "incomplete_frozen_transport")
    require(bool(spec["run_id"]) and bool(spec["trial_id"]) and observation["trial_id"] == spec["trial_id"] and
            spec["pattern_hash"] == source["protocol"]["pattern_hash"], "frozen_transport_identity_mismatch")
    require(spec["model_revision"] == observation["model_revision"] == observation["frozen_after"] ==
            observation["frozen_after_b"] == package["model_revision"], "frozen_model_changed")
    begin, end, gap = (number(spec[key]) for key in ("begin", "end", "maximum_sample_gap"))
    require(end > begin and gap > 64 * math.ulp(1.) * max(1., abs(begin), abs(end)), "unresolvable_frozen_window")
    channels = count(spec["channels"])
    expected_channels = 1 if source["configuration"]["model"]["branch"] else len(package["recognition_inputs"])
    require(channels == expected_channels, "frozen_channel_dimension_mismatch")
    with trace.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    header = ["time", "stimulus_a", "stimulus_b"] + [name for i in range(channels) for name in (f"soma_a{i}", f"soma_b{i}")]
    require(bool(rows) and rows[0] == header and all(len(row) == len(header) for row in rows[1:]), "damaged_frozen_csv")
    values = [[float(item) for item in row] for row in rows[1:]]
    require(3 <= len(values) == count(observation["sample_count"]) <= count(spec["maximum_samples"]) and
            all(math.isfinite(item) for row in values for item in row), "invalid_frozen_samples")
    require(equal(values[0][0], begin) and not after(end, values[-1][0]) and not after(values[-1][0], end + gap) and
            equal(observation["last_sample_time"], values[-1][0]), "incomplete_frozen_coverage")
    require(all(b[0] > a[0] and not after(b[0], a[0] + gap) for a, b in zip(values, values[1:])), "frozen_sample_gap_or_duplicate")
    require(all(row[1] == row[2] and all(row[3 + 2*i] == row[4 + 2*i] for i in range(channels)) for row in values),
            "frozen_pair_waveform_mismatch")
    variation = max(max(row[3 + 2*i] for row in values) - min(row[3 + 2*i] for row in values) for i in range(channels))
    maximum = max(abs(row[3 + 2*i]) for row in values for i in range(channels))
    require(variation > 1e-6 and equal(variation, observation["soma_variation"]) and
            equal(maximum, observation["maximum_soma"]) and observation["emitted"] is True and any(row[1] > 0 for row in values),
            "constant_or_unstimulated_frozen_pair")
    return {"complete": True, "sample_count": len(values), "paired_values_exact": True,
            "soma_variation": variation, "spikes_known": False, "evaluation_verdict": None}


def audit_recognition_source(package: dict, source_case: tuple) -> dict:
    """Check conversion and complete solo primaries without inventing a frozen probe."""
    return _audit_derivation(package, source_case)


def audit_recognition_state(package: dict, source_case: tuple, spec: dict, observation: dict, trace: Path) -> dict:
    try:
        return _audit(package, source_case, spec, observation, trace)
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError, IndexError, OverflowError, struct.error) as error:
        raise EvidenceError("malformed_recognition_evidence:" + str(error)) from error


def load_case(path: Path) -> tuple:
    require(path.name.endswith("_recognition_state.json"), "unexpected_recognition_filename")
    stem = path.name.removesuffix("_recognition_state.json")
    return (load(path), load_solo(path.with_name(stem + "_learned_state.json")),
            load(path.with_name(stem + "_recognition_probe_spec.json")),
            load(path.with_name(stem + "_recognition_roundtrip.json")), path.with_name(stem + "_recognition_roundtrip.csv"))


def audit_fresh_recognition_transport(source_case: tuple, observation: dict, trace: Path) -> dict:
    """Compare an actual fresh-process waveform with independently audited source data.

    This verifies transport evidence, not process provenance, native XML execution
    or recognition quality. Integration XML/runtime manifests establish execution.
    """
    try:
        source_audit = audit_recognition_state(*source_case)
        package, _, spec, _, paired_trace = source_case
        require(set(observation) == {"kind", "schema_version", "trial_id", "model_revision", "complete",
                "sample_count", "last_sample_time", "emitted", "soma_variation", "frozen_after", "scientific_verdict"},
                "fresh_transport_field_set_mismatch")
        require(observation["kind"] == "native_recognition_fresh_process_observation" and
                type(observation["schema_version"]) is int and observation["schema_version"] == 1,
                "unknown_fresh_transport_schema")
        require(observation["complete"] is True and observation["emitted"] is True and
                observation["scientific_verdict"] is None, "incomplete_fresh_transport")
        require(observation["trial_id"] == spec["trial_id"] and observation["model_revision"] ==
                observation["frozen_after"] == package["model_revision"], "fresh_transport_identity_mismatch")
        channels = count(spec["channels"])
        with paired_trace.open(encoding="utf-8", newline="") as stream:
            source_rows = list(csv.reader(stream))
        indices = [0, 1] + [3 + 2*i for i in range(channels)]
        expected = [[row[i] for i in indices] for row in source_rows[1:]]
        with trace.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        header = ["time", "stimulus"] + [f"soma{i}" for i in range(channels)]
        require(bool(rows) and rows[0] == header and all(len(row) == len(header) for row in rows[1:]),
                "damaged_fresh_transport_csv")
        values = [[float(item) for item in row] for row in rows[1:]]
        require(len(values) == len(expected) == count(observation["sample_count"]) and
                all(math.isfinite(item) for row in values for item in row), "invalid_fresh_transport_samples")
        require(values == [[float(item) for item in row] for row in expected], "fresh_transport_waveform_mismatch")
        variation = max(max(row[2+i] for row in values) - min(row[2+i] for row in values) for i in range(channels))
        require(equal(observation["last_sample_time"], values[-1][0]) and
                equal(observation["soma_variation"], variation) and variation > 1e-6, "fresh_transport_summary_mismatch")
        projected = ",".join(header) + "\n" + "".join(",".join(row) + "\n" for row in expected)
        return {"auditor_version": AUDITOR_VERSION, "source_audit": source_audit, "complete": True,
                "sample_count": len(values), "waveform_values_exact": True,
                "waveform_bytes_exact": trace.read_bytes() == projected.encode("utf-8"),
                "frozen_model_revision": package["model_revision"], "native_import_verified": False,
                "process_provenance_verified": False, "spikes_known": False, "evaluation_verdict": None}
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError, IndexError, OverflowError, struct.error) as error:
        raise EvidenceError("malformed_fresh_recognition_evidence:" + str(error)) from error
