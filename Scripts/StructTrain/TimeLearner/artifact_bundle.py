"""Lossless primary bundles for the external store; figures in worker cache."""
import gzip
import hashlib
import json
import re
import shutil
import tarfile
from pathlib import Path

from .native_evidence import load, require, parse_json_bytes
from .model_identity import canonical_model_sha256
from .native_test_reports import inventory_native_test_run


def _sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""): digest.update(chunk)
    return digest.hexdigest()


def _name(value):
    require(type(value) is str and value and "\\" not in value and ":" not in value
            and not value.startswith("/") and all(p not in ("", ".", "..") for p in value.split("/")),
            "unsafe_primary_bundle_path")
    return value


def _write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def verify_packaged_run_closure(files):
    """Check that archived byte snapshots preserve each included run manifest.

    This is an inclusion/integrity gate after the production run audit, not a
    scientific validity or arbitrary-process attestation. Cache exclusions must
    never remove input/source just because a code cache also uses that name.
    """
    require(type(files) is dict and files and all(type(raw) is bytes for raw in files.values()),
            "invalid_packaged_run_snapshot")
    records = {name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
               for name, raw in files.items()}
    manifests = {name: raw for name, raw in files.items() if Path(name).name == "run-manifest.json"}
    return verify_packaged_run_inventory(records, manifests)


def _recorded_run_inclusion(run, prefix, expected, records):
    """Check declared recording byte bindings; never attest format or science."""
    from .recording_policy import validate_policy
    value=run.get('recording')
    fields={'effective_policy','envelope_sha256','attempt_identity','status','containers','indexes',
            'samples','logical_observations','scientific_verdict'}
    invalid=type(value) is dict and value.get('status')=='recording_invalid'
    sourced=type(value) is dict and 'input_sources' in value
    require(type(value) is dict and set(value)==fields|({'diagnostic_reason'} if invalid else set()) |
            ({'input_sources','source_envelope_sha256'} if sourced else set()) and
            'process_policy' in run and value['scientific_verdict'] is None,'packaged_recording_schema')
    policy=validate_policy(value['effective_policy'])
    require(type(run.get('job_sha256')) is str and re.fullmatch('[0-9a-f]{64}',run['job_sha256']),
            'packaged_recording_identity')
    attempt=canonical_model_sha256(dict(job_sha256=run['job_sha256'],recording=policy))
    if sourced:
        from .recording_source_jobs import validate_sources
        declarations=validate_sources(value['input_sources'])
        signature=value['source_envelope_sha256']
        require(type(signature) is str and re.fullmatch('[0-9a-f]{64}',signature),
                'packaged_recording_source_identity')
        attempt=canonical_model_sha256(dict(recording_attempt=attempt,source_envelope_sha256=signature))
        require(prefix+'input/recorded-source-job.json' in expected,'packaged_recording_source_input_missing')
        for declaration in declarations:
            ref=declaration['container'];path=prefix+'input/'+_name(ref['path'])
            require(path in expected and records[path]=={k:ref[k] for k in ('bytes','sha256')},
                    'packaged_recording_source_carrier_changed')
        if value['status'] in ('verified','legacy_validated'):
            require(prefix+'native/recording-input.json' in expected,'packaged_recording_input_provenance_missing')
    require(type(run.get('job_sha256')) is str and re.fullmatch('[0-9a-f]{64}',run['job_sha256']) and
            type(value['envelope_sha256']) is str and re.fullmatch('[0-9a-f]{64}',value['envelope_sha256']) and
            value['attempt_identity']==attempt,
            'packaged_recording_identity')
    require(prefix+'input/job.json' in expected and prefix+'input/recorded-job.json' in expected,
            'packaged_recording_input_missing')
    require(value['status'] in ('verified','legacy_validated','unverified','recording_invalid') and
            type(value['containers']) is list and type(value['indexes']) is list,'packaged_recording_status')
    if invalid:
        require(type(value['diagnostic_reason']) is str and bool(value['diagnostic_reason'].strip()),
                'packaged_recording_diagnostic_reason')
    if value['status']=='verified':
        require(policy['format']=='nmrec-v1' and len(value['containers'])==len(value['indexes'])==1 and
                all(type(r) is dict for r in value['containers']+value['indexes']) and
                value['containers'][0].get('path')=='recording.nmrec' and
                value['indexes'][0].get('path')=='recording.nmrec.index','packaged_recording_container_set')
        for field in ('samples','logical_observations'):
            require(type(value[field]) is int and 0<=value[field]<=2**53-1,'packaged_recording_counter')
        for ref in value['containers']+value['indexes']:
            require(type(ref) is dict and set(ref)=={'path','bytes','sha256'} and type(ref['bytes']) is int and
                    ref['bytes']>=0 and type(ref['sha256']) is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']),
                    'packaged_recording_reference')
            path=prefix+'native/'+_name(ref['path'])
            require(path in expected and records[path]=={k:ref[k] for k in ('bytes','sha256')},
                    'packaged_recording_binding_changed')
        require(all(prefix+'native/'+name in expected for name in ('recording-envelope.json','recording-status.json')),
                'packaged_recording_terminal_missing')
    else:
        require(not value['containers'] and not value['indexes'] and value['samples'] is None and
                value['logical_observations'] is None,'packaged_recording_unverified_counters')
        if value['status']=='legacy_validated':
            require(policy['format']=='legacy' and prefix+'native/recording-envelope.json' in expected,
                    'packaged_recording_legacy_policy')


def verify_packaged_run_inventory(records, manifests):
    """Inclusion gate over independently hashed bytes, suitable for streaming.

    This does not replace audit_run_manifest or attest archived process claims.
    Callers must compute records from the actual archive, never trust a bundle's
    declared hashes as proof that its members were read.
    """
    require(type(records) is dict and records and type(manifests) is dict,
            "invalid_packaged_run_snapshot")
    for name, record in records.items():
        _name(name)
        require(type(record) is dict and set(record) == {"bytes", "sha256"} and
                type(record["bytes"]) is int and record["bytes"] >= 0 and
                type(record["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", record["sha256"]),
                "invalid_packaged_run_inventory_record")
    require(set(manifests) == {name for name in records if Path(name).name == "run-manifest.json"},
            "packaged_run_manifest_set_changed")
    require(bool(manifests), "missing_packaged_run_manifests")
    artifacts = 0
    for name, raw in manifests.items():
        require(type(raw) is bytes and records[name] ==
                {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
                "packaged_run_manifest_bytes_changed")
        run = parse_json_bytes(raw)
        require(type(run) is dict and type(run.get("kind")) is str and run.get("kind") in {"timelearner_post_tune_run_manifest", "timelearner_calibration_run_manifest",
                "timelearner_native_pipeline_run_manifest"}
                and type(run.get("schema_version")) is int and
                run["schema_version"] in ((1, 2, 3, 4, 5, 6) if run["kind"] == "timelearner_native_pipeline_run_manifest" else (1, 2, 6)),
                "unknown_packaged_run_manifest")
        require(run.get("sha256") == canonical_model_sha256({k: v for k, v in run.items() if k != "sha256"}),
                "packaged_run_manifest_digest_changed")
        rows = run.get("artifacts")
        require(type(rows) is list and 0 < len(rows) <= 100000, "invalid_packaged_run_inventory")
        prefix = name.removesuffix("run-manifest.json")
        expected = set()
        for row in rows:
            require(type(row) is dict and set(row) == {"path", "bytes", "sha256"}, "invalid_packaged_run_artifact")
            path = prefix+_name(row["path"])
            require(path not in expected and type(row["bytes"]) is int and row["bytes"] >= 0 and
                    type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
                    "invalid_packaged_run_artifact")
            expected.add(path)
            require(path in records, "packaged_run_missing_artifact:"+path)
            require(records[path] == {"bytes": row["bytes"], "sha256": row["sha256"]},
                    "packaged_run_artifact_bytes_changed:"+path)
        require({path for path in records if path.startswith(prefix) and path != name} == expected,
                "packaged_run_has_unrecorded_artifacts")
        if run["kind"] == "timelearner_native_pipeline_run_manifest":
            from .native_pipeline_worker import FIELDS
            require(type(run.get("operation")) is str and run["operation"] in FIELDS,
                    "unknown_packaged_pipeline_operation")
            require(run["schema_version"] in (4, 5, 6) or
                    (run["schema_version"] == 3) == (run["operation"] == "diagnostic-evaluate"),
                    "packaged_pipeline_schema_operation_mismatch")
            if run['schema_version'] == 5:
                from .job_source_transport import TRANSPORT
                require(run['operation'] in ('export', 'evaluate', 'diagnostic-evaluate', 'physical-model-evaluate') and
                        run.get('job_source_transport') ==
                            {'transport': TRANSPORT, 'path': 'input/native-job-source.json'} and
                        'process_policy' in run,
                        'packaged_pipeline_file_source_schema')
                require(prefix+'input/native-job-source.json' in expected and
                        prefix+'input/job.json' in expected,
                        'packaged_pipeline_file_source_missing')
        if run['schema_version']==6:_recorded_run_inclusion(run,prefix,expected,records)
        native_cold = (run["kind"] == "timelearner_native_pipeline_run_manifest" and
                       (run["operation"] in {"train", "preflight"} or
                        run["operation"] == "probe" and run.get("source_package_path") is None))
        if native_cold:
            require(run.get("source_package_path") is None, "packaged_cold_run_has_source_package")
        else:
            require(type(run.get("source_package_path")) is str and prefix+_name(run["source_package_path"]) in expected,
                    "packaged_run_missing_source_package")
        artifacts += len(expected)
    return {"run_snapshots_verified": len(manifests), "artifact_entries_verified": artifacts, "scientific_verdict": None}


def verify_pipeline_archive(archive, bundle, maximum_bytes=8*1024**3, *, compatibility=None):
    """Stream an existing worker archive and bind all actual run inventories.

    No extraction, rewriting, process attestation or scientific verdict occurs.
    Model/run audits and fresh worker closure remain separate mandatory gates.
    """
    from .external_archive import locate
    from .portable_primary import ALIAS_ADAPTER, _alias, alias_inventory_plan
    require(compatibility in (None, ALIAS_ADAPTER), 'unknown_bundle_restoration_adapter')
    archive = locate(archive).resolve(strict=True)
    require(type(maximum_bytes) is int and maximum_bytes > 0 and type(bundle) is dict and
            type(bundle.get("members")) is dict and bundle["members"], "invalid_pipeline_archive_inventory")
    require(type(bundle.get("archive_bytes")) is int and archive.stat().st_size == bundle["archive_bytes"] and
            type(bundle.get("archive_sha256")) is str and _sha(archive) == bundle["archive_sha256"],
            "pipeline_archive_checksum_mismatch")
    declared = bundle["members"];records = {};manifests = {};total = 0
    for name, record in declared.items():
        _name(name)
        require(type(record) is dict and set(record) == {"bytes", "sha256"} and
                type(record["bytes"]) is int and record["bytes"] >= 0 and
                type(record["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", record["sha256"]),
                "invalid_pipeline_archive_record")
        total += record["bytes"]
    require(total <= maximum_bytes, "pipeline_archive_exceeds_budget")
    # The production compact producer uses explicit schema2 content references
    # to earlier regular members. They represent retained bytes, not filesystem
    # links to follow. Legacy inventories do not gain permission to use links.
    references = False
    if bundle.get('kind') == 'compact_native_primary':
        from .portable_primary import _bundle_version
        references = _bundle_version(bundle) == 2
        if references:
            unique = {(r['sha256'], r['bytes']) for r in declared.values()}
            require(type(bundle['expanded_bytes']) is int and bundle['expanded_bytes'] == total and
                    type(bundle['unique_content_bytes']) is int and
                    bundle['unique_content_bytes'] == sum(size for _, size in unique),
                    'pipeline_content_reference_totals_invalid')
    document_names = {n for n in declared if Path(n).name == 'run-manifest.json'}
    if compatibility == ALIAS_ADAPTER:
        from pathlib import PurePosixPath
        for name in declared:
            if _alias(name):
                document_names.add((PurePosixPath(name).parents[2]/'process/owned-process.json').as_posix())
    require(document_names <= set(declared), 'bundle_alias_owner_missing')
    manifest_identities = {(declared[n]['sha256'], declared[n]['bytes']) for n in document_names}
    regular = set();manifest_content = {}
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            name = _name(member.name)
            require(name not in records and name in declared, "unexpected_pipeline_archive_member")
            is_manifest = name in document_names
            identity = (declared[name]['sha256'], declared[name]['bytes'])
            retain = identity in manifest_identities
            require(not retain or declared[name]['bytes'] <= 16*1024**2, "packaged_run_manifest_too_large")
            if member.islnk():
                target = _name(member.linkname)
                require(references and member.size == 0 and target in regular and
                        records[target] == declared[name], "unexpected_pipeline_archive_member")
                records[name] = dict(records[target])
                if is_manifest:manifests[name] = manifest_content[identity]
                continue
            require(member.isfile() and member.size == declared[name]["bytes"],
                    "unexpected_pipeline_archive_member")
            digest = hashlib.sha256();size = 0;raw = bytearray()
            with tar.extractfile(member) as stream:
                for chunk in iter(lambda: stream.read(1024**2), b""):
                    digest.update(chunk);size += len(chunk)
                    if retain:raw.extend(chunk)
            actual = {"bytes": size, "sha256": digest.hexdigest()}
            require(actual == declared[name], "pipeline_archive_member_bytes_changed:"+name)
            records[name] = actual
            regular.add(name)
            if retain:manifest_content[identity] = bytes(raw)
            if is_manifest:manifests[name] = manifest_content[identity]
    require(set(records) == set(declared), "pipeline_archive_member_set_changed")
    aliases = alias_inventory_plan(records, manifests) if compatibility == ALIAS_ADAPTER else []
    omitted = {row['omitted_alias'] for row in aliases}
    proof = verify_packaged_run_inventory({n:r for n,r in records.items() if n not in omitted},
        {n:raw for n,raw in manifests.items() if Path(n).name == 'run-manifest.json'})
    return {**proof, "archive_members_verified": len(records), "primary_bytes_verified": total,
            "archive_sha256": bundle["archive_sha256"], 'compatibility':compatibility,
            'verified_redundant_aliases':aliases, "scientific_verdict": None}


def canonicalize_pipeline_archive(source, archive, bundle, output, maximum_bytes=8*1024**3):
    """Create a separate regular-file archive from an audited, frozen worker.

    Old producers used tar.add on glog severity symlinks even though native run
    inventories intentionally exclude them. Only the existing owner/hash-bound
    glog adapter may omit such duplicates. Original bytes and archive stay in
    place; every other member must survive with its original content hash.
    Fresh worker closure and model audits are the caller's responsibility.
    """
    from .portable_primary import _alias_plan, _record as validate_record
    source, archive, output = Path(source).resolve(strict=True), Path(archive).resolve(strict=True), Path(output).resolve()
    require(not output.exists() and not output.is_relative_to(source) and not source.is_relative_to(output),
            "canonical_pipeline_output_overlap")
    require(type(bundle) is dict and type(bundle.get("members")) is dict and bundle["members"] and
            type(maximum_bytes) is int and maximum_bytes > 0, "invalid_pipeline_archive_inventory")
    declared = bundle["members"]
    for name, record in declared.items():
        _name(name);validate_record(record)
        path = source/name
        require(path.is_file() and path.resolve(strict=True).is_relative_to(source) and
                all(not parent.is_symlink() for parent in path.parents if parent != source and parent.is_relative_to(source)),
                "canonical_pipeline_source_missing_or_outside_root:"+name)
    require(sum(r["bytes"] for r in declared.values()) <= maximum_bytes, "pipeline_archive_exceeds_budget")
    require(type(bundle.get("archive_bytes")) is int and archive.stat().st_size == bundle["archive_bytes"] and
            _sha(archive) == bundle.get("archive_sha256"), "pipeline_archive_checksum_mismatch")
    aliases = _alias_plan(source, declared);omitted = {row["omitted_alias"]: row for row in aliases}
    for name in declared:
        require(not (source/name).is_symlink() or name in omitted, "canonical_pipeline_unknown_source_symlink")
    seen = set();links = 0
    # Verify original regular bytes as well as link headers. A new archive may
    # never conceal a damaged original payload behind unchanged directory data.
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            name = _name(member.name)
            require(name in declared and name not in seen, "unexpected_pipeline_source_archive_member")
            seen.add(name)
            if member.issym():
                require(name in omitted and member.size == 0 and member.linkname == Path(member.linkname).name and
                        (Path(name).parent/member.linkname).as_posix() == omitted[name]["retained_target"],
                        "unverified_pipeline_source_archive_link")
                links += 1
                continue
            require(member.isfile() and member.size == declared[name]["bytes"],
                    "unexpected_pipeline_source_archive_member")
            digest = hashlib.sha256();size = 0
            with tar.extractfile(member) as stream:
                for chunk in iter(lambda: stream.read(1024**2), b""):
                    digest.update(chunk);size += len(chunk)
            require({"bytes": size, "sha256": digest.hexdigest()} == declared[name],
                    "pipeline_source_archive_member_bytes_changed:"+name)
    require(seen == set(declared), "pipeline_source_archive_member_set_changed")
    retained = {name: record for name, record in declared.items() if name not in omitted}
    output.mkdir(parents=True)
    target = output/"primary.tar.xz"
    with tarfile.open(target, "w:xz", preset=3, format=tarfile.PAX_FORMAT) as tar:
        for name, record in sorted(retained.items()):
            path = source/name
            require(not path.is_symlink() and path.stat().st_size == record["bytes"],
                    "canonical_pipeline_source_changed:"+name)
            info = tarfile.TarInfo(name);info.size = record["bytes"];info.mode = 0o644
            with path.open("rb") as stream:tar.addfile(info, stream)
    result = {"kind": "timelearner_canonical_pipeline_archive", "schema_version": 1,
              "members": retained, "archive_bytes": target.stat().st_size, "archive_sha256": _sha(target),
              "source_archive_sha256": bundle["archive_sha256"], "source_archive_bytes": bundle["archive_bytes"],
              "source_archive_members_verified": len(seen), "source_archive_links_verified": links,
              "omitted_duplicate_glog_aliases": aliases, "original_archive_unchanged": True,
              "scientific_verdict": None}
    result["pipeline_closure"] = verify_pipeline_archive(target, result, maximum_bytes)
    require(_sha(archive) == bundle["archive_sha256"], "pipeline_source_archive_changed")
    _write(output/"bundle.json", result)
    return result


def pack_native_tests(contract, artifacts, output, selected_report, maximum_bytes=8*1024**3):
    root = artifacts.resolve(strict=True); report = selected_report.resolve(strict=True)
    require(not output.resolve().is_relative_to(root) and not output.resolve().is_relative_to(report),
            "bundle_output_must_be_outside_sources")
    inventory = inventory_native_test_run(contract, root)
    require((root/"native-exit-status.txt").read_text().strip() == "0", "native_execution_not_completed")
    for required in ("runtime-before.json", "runtime-after.json", "source-closure.txt"):
        require((root/required).is_file(), "primary_bundle_requires_runtime_and_source_closure")
    sources = {"native/"+p.name: p for p in (root/"native").iterdir()}
    # Native fixture output files and terminal provenance only. Generated
    # figures/ is intentionally excluded; the complete raw records remain.
    sources.update({p.name: p for p in root.iterdir() if p.is_file()
                    and p.suffix.lower() not in (".png", ".svg", ".pdf", ".html")})
    sources["contract.json"] = contract
    require(all(p.is_file() and not p.is_symlink() for p in sources.values()), "primary_bundle_requires_regular_files")
    entries = [{"path": _name(name), "bytes": p.stat().st_size, "sha256": _sha(p),
                "role": "primary_trace" if p.suffix == ".csv" else "native_record" if name.startswith("native/") else "provenance"}
               for name, p in sorted(sources.items())]
    require(type(maximum_bytes) is int and maximum_bytes > 0
            and sum(e["bytes"] for e in entries) <= maximum_bytes, "primary_bundle_exceeds_extraction_budget")
    # Bind selected figures to packets/CSV from THIS producer, including /probe
    # wrappers. Equal trial IDs alone do not establish this association.
    rendered = load(report/"report/manifest.json")
    require(len(rendered["groups"]) == len(inventory["groups"]), "selected_report_group_coverage_mismatch")
    primary = {}
    for actual, expected in zip(rendered["groups"], inventory["groups"]):
        require(actual["identity"] == expected["identity"] and actual["trials"] == expected["trials"],
                "selected_report_primary_inventory_mismatch")
        folder = "report/"+Path(_name(actual["report"])).parent.as_posix()
        for index, trial in enumerate(expected["trials"]):
            primary[folder+f"/probe-{index:04d}"] = trial
    qa = load(report/"pdf-qa/manifest.json")
    require(qa.get("kind") == "timelearner_full_native_visual_pdf_qa" and type(qa.get("schema_version")) is int and qa["schema_version"] == 1
            and type(qa.get("records")) is list and bool(qa["records"]), "unknown_selected_figure_source")
    selected = []; names = set(); runtime = None
    for item in qa["records"]:
        name = _name(item["preview"])
        require("/" not in name and name.endswith(".png") and name not in names, "invalid_selected_figure_name")
        png = report/"pdf-qa"/name; pdf = report/_name(item["source_relative"])
        require(not png.is_symlink() and not pdf.is_symlink() and _sha(png) == item["preview_sha256"]
                and _sha(pdf) == item["source_sha256"], "selected_figure_source_checksum_mismatch")
        probe = pdf.parent.parent
        packet = load(probe/"primary/probe.json")
        key = probe.relative_to(report).as_posix()
        require(key in primary, "selected_figure_not_bound_to_primary_bundle")
        original = load(root/"native"/primary[key]["source_packet"])
        if primary[key]["json_pointer"]: original = original["probe"]
        require(packet == original and _sha(probe/"primary/trace.csv") == primary[key]["trace_sha256"],
                "selected_figure_not_bound_to_primary_bundle")
        actual_runtime = load(probe/"manifest.json")["runtime"]
        if runtime is None: runtime = actual_runtime
        require(runtime == actual_runtime, "inconsistent_selected_figure_runtime")
        selected.append({"path": "selected/"+name, "sha256": _sha(png), "bytes": png.stat().st_size,
                         "source_pdf_sha256": item["source_sha256"], "source_view": item["source_relative"],
                         "source_packet": primary[key]["source_packet"], "json_pointer": primary[key]["json_pointer"],
                         "source_trace": primary[key]["source_trace"]})
        names.add(name)
    provenance = load(report/"input-verification.json")
    renderer = provenance["renderer_root"]
    require(type(renderer) is str and re.fullmatch("[0-9a-f]{40}", renderer), "invalid_bundle_renderer_root")
    output.mkdir(parents=True, exist_ok=False)
    archive = output/"primary.tar.gz"
    with archive.open("xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for entry in entries:
                info = tarfile.TarInfo(entry["path"]); info.size = entry["bytes"]; info.mode = 0o644
                with sources[entry["path"]].open("rb") as stream: tar.addfile(info, stream)
    (output/"selected").mkdir()
    for entry in selected: shutil.copyfile(report/"pdf-qa"/Path(entry["path"]).name, output/entry["path"])
    manifest = {"kind": "timelearner_primary_artifact_bundle", "schema_version": 1,
                "archive": {"file": archive.name, "sha256": _sha(archive), "bytes": archive.stat().st_size},
                "files": entries, "selected_figures": selected,
                "inventory": {k: v for k, v in inventory.items() if k != "groups"},
                "render_recipe": {"renderer_root": renderer, "runtime": runtime,
                    "command": "python3 -m Scripts.StructTrain.TimeLearner report EXTRACTED/contract.json --format native-test-run --artifacts EXTRACTED --output NEW_CACHE"},
                "scientific_verdict": None, "global_visual_acceptance": False}
    _write(output/"manifest.json", manifest)
    # A source changed during snapshot must not become a certified archive.
    require(all(_sha(sources[e["path"]]) == e["sha256"] for e in entries), "primary_source_changed_during_bundle")
    _write(output/"SHA256SUMS.json", {p.relative_to(output).as_posix(): _sha(p) for p in sorted(output.rglob("*")) if p.is_file()})
    verify_bundle(output, maximum_bytes)
    return {"kind": manifest["kind"], "primary_files": len(entries), "archive_bytes": archive.stat().st_size,
            "uncompressed_bytes": sum(e["bytes"] for e in entries), "selected_figures": len(selected), "scientific_verdict": None}


def _read_archive(bundle, manifest, output=None, maximum_bytes=8*1024**3):
    entries = manifest["files"]
    require(type(entries) is list and bool(entries), "empty_primary_bundle")
    expected = {}
    for entry in entries:
        require(type(entry) is dict and set(entry) == {"path", "bytes", "sha256", "role"}, "unknown_primary_bundle_entry")
        name = _name(entry["path"])
        require(name not in expected and type(entry["bytes"]) is int and entry["bytes"] >= 0
                and type(entry["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", entry["sha256"]) is not None
                and entry["role"] in ("primary_trace", "native_record", "provenance"), "invalid_primary_bundle_entry")
        expected[name] = entry
    require(sum(e["bytes"] for e in entries) <= maximum_bytes, "primary_bundle_exceeds_extraction_budget")
    seen = set()
    from .external_archive import locate
    with gzip.open(locate(bundle/"primary.tar.gz"), "rb") as zipped:
        with tarfile.open(fileobj=zipped, mode="r:") as tar:
            for member in tar:
                name = _name(member.name)
                require(member.isfile() and name in expected and name not in seen
                        and member.size == expected[name]["bytes"], "unexpected_primary_archive_member")
                digest = hashlib.sha256(); size = 0
                target = None
                if output is not None:
                    path = output/name; path.parent.mkdir(parents=True, exist_ok=True); target = path.open("xb")
                try:
                    with tar.extractfile(member) as stream:
                        for chunk in iter(lambda: stream.read(1024*1024), b""):
                            digest.update(chunk); size += len(chunk)
                            if target is not None: target.write(chunk)
                finally:
                    if target is not None: target.close()
                require(size == expected[name]["bytes"] and digest.hexdigest() == expected[name]["sha256"], "primary_archive_payload_mismatch")
                seen.add(name)
        for tail in iter(lambda: zipped.read(1024*1024), b""):
            require(not any(tail), "nonzero_trailing_primary_archive_data")
    require(seen == set(expected), "missing_primary_archive_member")


def verify_bundle(bundle, maximum_bytes=8*1024**3):
    root = bundle.resolve(strict=True); manifest = load(root/"manifest.json")
    require(set(manifest) == {"kind", "schema_version", "archive", "files", "selected_figures", "inventory", "render_recipe",
                             "scientific_verdict", "global_visual_acceptance"}
            and manifest.get("kind") == "timelearner_primary_artifact_bundle" and type(manifest.get("schema_version")) is int
            and manifest["schema_version"] == 1 and manifest["scientific_verdict"] is None
            and manifest["global_visual_acceptance"] is False, "unknown_primary_artifact_bundle")
    archive = manifest["archive"]
    from .external_archive import locate, logical_file_names
    primary = locate(root/'primary.tar.gz')
    require(type(archive) is dict and set(archive) == {"file", "bytes", "sha256"}
            and archive["file"] == "primary.tar.gz" and type(archive["bytes"]) is int and archive["bytes"] > 0
            and type(archive["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", archive["sha256"]) is not None
            and not (root/archive["file"]).is_symlink()
            and primary.stat().st_size == archive["bytes"] and _sha(primary) == archive["sha256"],
            "primary_archive_checksum_mismatch")
    _read_archive(root, manifest, maximum_bytes=maximum_bytes)
    seen = set()
    require(type(manifest["selected_figures"]) is list and bool(manifest["selected_figures"]), "missing_selected_bundle_figures")
    for figure in manifest["selected_figures"]:
        name = _name(figure["path"])
        require(name.startswith("selected/") and name.endswith(".png") and name not in seen, "invalid_bundle_selected_figure")
        logical = root/name
        path = locate(logical)
        require(logical.resolve().is_relative_to(root) and not logical.is_symlink()
                and path.stat().st_size == figure["bytes"] and _sha(path) == figure["sha256"], "selected_figure_checksum_mismatch")
        seen.add(name)
    checksums = load(root/"SHA256SUMS.json")
    require(set(checksums) == seen | {"manifest.json", "primary.tar.gz"}, "unexpected_primary_bundle_checksum_set")
    actual_files = logical_file_names(root)-{'SHA256SUMS.json'}
    require(actual_files == set(checksums), "unaccounted_primary_bundle_file")
    for name, expected in checksums.items():
        path = locate(root/_name(name))
        require(not path.is_symlink() and type(expected) is str and _sha(path) == expected, "primary_bundle_file_checksum_mismatch")
    return manifest


def extract_bundle(bundle, output, maximum_bytes=8*1024**3):
    root = bundle.resolve(strict=True)
    require(not output.resolve().is_relative_to(root), "extraction_must_be_outside_bundle")
    manifest = verify_bundle(root, maximum_bytes)
    output.mkdir(parents=True, exist_ok=False)
    _read_archive(root, manifest, output, maximum_bytes)
    return {"kind": "timelearner_primary_bundle_extraction", "files": len(manifest["files"]),
            "archive_sha256": manifest["archive"]["sha256"], "scientific_verdict": None}
