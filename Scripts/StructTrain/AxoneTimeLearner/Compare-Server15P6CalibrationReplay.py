"""Compare eight complete v3 calibrations with the real closed v4 span25 group.

This sidecar reads archives only. It neither admits a failed native attempt nor
transfers classification or training attestations between execution profiles.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import re
import socket
import sys
import traceback

OLD_SEAL = 'p6-interrupted-calibration-d72d40bf-analysis-02'
OLD_MANIFEST = 'f9408dc14bf277ebc31341905424a5f00c40f098560ec874c30f187a4aac6061'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def compare_trace(case_id, key, a, b):
    need(isinstance(a, bytes) and isinstance(b, bytes) and a == b,
         'replay_csv_bytes_changed:' + case_id + '/' + key)
    return dict(id=key, bytes=len(a), sha256=sha(a))


def complete_windows(rows):
    need(len(rows) == 17 and {r['id'] for r in rows} == {f'cal{i}' for i in range(17)},
         'replay_exact_seventeen_characterization_windows_required')


def same_parent(old, study, corpus_raw, imported):
    need(old['case_id'] == study['id'] and study['span_ms'] == 25 and
         study['complete'] is True and study['classification_evaluated'] is True and
         old['parent_native_manifest_sha256'] == study['parent_native_manifest_sha256'] and
         old['parent_analysis_manifest_sha256'] == study['parent_analysis_manifest_sha256'] and
         old['corpus_sha256'] == sha(corpus_raw) and old['imported_identity'] == imported,
         'replay_case_corpus_or_imported_p5_parent_changed')


def main(args):
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    need(re.fullmatch('[0-9a-f]{40}', args.root_commit), 'replay_exact_execution_root')
    source = args.source_root.resolve(strict=True)
    data = args.data_root.resolve(strict=True)
    output = args.output.resolve()
    need(data == DATA and output.parent == data / 'Experiments' and not output.exists(),
         'replay_fresh_external_analysis_required')
    sys.path.insert(0, str(source))
    sys.path.insert(0, str(source / SCRIPTS))
    from Scripts.StructTrain.AxoneTimeLearner import all_span_local_evaluation as e
    from Scripts.StructTrain.AxoneTimeLearner import local_evaluation_group_state as group
    h = e.h
    seal = h.load('p6_calibration_replay_archive', source / SCRIPTS / 'Seal-Server15Attempt.py')
    codec = h.load('p6_calibration_replay_payload', source / SCRIPTS / 'Analyze-Server15CanonicalStudy.py')
    seal.root_identity(data, h.ARCHIVE)
    output.mkdir()
    result = dict(kind='axone_p6_calibration_replay_analysis', schema_version=1,
                  analysis_complete=False, model_executed=False, new_training=False,
                  classification_attested=False, failed_native_accepted=False,
                  independent_observations_added=0, scientific_verdict=None,
                  root_commit=args.root_commit, producer_sha256=sha(Path(__file__).read_bytes()), cases=[])
    try:
        old_pointer = h.verified_pointer(data, data / 'Seals' / OLD_SEAL / 'pointer.archive.json', seal, False)
        need(old_pointer['manifest']['sha256'] == OLD_MANIFEST, 'replay_old_analysis_changed')
        old_folder = h.member(data, old_pointer['attempt_relative'])
        baseline = read(old_folder / 'result.json')
        need(baseline['analysis_complete'] is True and baseline['complete_calibrations'] == 8 and
             baseline['verified_complete_windows'] == 136, 'replay_eight_complete_baselines_required')
        with redirect_stdout(io.StringIO()):
            proof = group.verify(data, args.native_group_pointer, seal, args.root_commit, source)
        need(proof['span_ms'] == 25 and proof['native_cases'] == 10,
             'replay_real_closed_v4_span25_group_required')
        new_pointer = read(args.native_group_pointer)
        actual = read(h.member(data, new_pointer['attempt_relative']) / 'result.json')
        need(e.PROTOCOL == 'P6-all-spans-local-m4-evaluation-v4', 'replay_v4_reader_required')
        for case in baseline['cases']:
            if not case['calibration_reuse_verified']:
                continue
            case_id = case['case_id']
            old = read(old_folder / (case_id + '.json'))
            old_path = h.member(data, old['native_pointer_relative'])
            # Old native attempts intentionally failed after Cal: verify their
            # bytes and closure without treating them as successful P6 results.
            with redirect_stdout(io.StringIO()):
                seal.verify(argparse.Namespace(data_root=data, archive_id=h.ARCHIVE,
                    verify_pointer=old_path, maximum_bytes=64 * 1024**3, maximum_files=1000000))
            old_native = read(old_path)
            need(old_native['manifest']['sha256'] == old['native_manifest_sha256'] and
                 old_native['status']['process_closure'] == 'bound_windows_job_closed' and
                 old_native['status']['native_checks_passed'] is False,
                 'replay_original_closed_negative_native_required')
            old_native_folder = h.member(data, old_native['attempt_relative'])
            before = old_native_folder / 'native-gate/native/AxoneAllSpansLocalM4Evaluation' / case_id
            row = actual['cases'][case_id]
            native = e.evaluation_case(data, Path(row['native_pointer']['path']), seal)
            actual_source, _ = h.checked_source(native)
            need(actual_source == source, 'replay_frozen_source_closure_changed')
            need(native['pointer']['manifest']['sha256'] == row['native_manifest_sha256'],
                 'replay_new_native_parent_changed')
            after = native['gate'] / 'native-gate/native/AxoneAllSpansLocalM4Evaluation' / case_id
            study = read(after / 'study.json')
            artifacts = {r['path']: r for r in study['artifacts']}
            need(len(artifacts) == len(study['artifacts']), 'replay_duplicate_artifact')
            def payload(name):
                keys = [k for k in (name, name + '.zlib') if k in artifacts]
                need(len(keys) == 1, 'replay_missing_payload:' + name)
                return codec.payload(after, artifacts[keys[0]])
            same_parent(old, study, payload('corpus.json'), json.loads(payload('imported-identity.json')))
            need(study['calibration_presentations'] == 17, 'replay_characterization_count_changed')
            # Keep memory bounded: each pair is checked and discarded separately.
            rows = []
            for window in old['window_records']:
                key = window['id']
                a = codec.payload(before, window['trace'])
                b = payload(key + '.csv')
                rows.append(compare_trace(case_id, key, a, b))
            complete_windows(rows)
            result['cases'].append(dict(case_id=case_id, windows=17, samples=17 * 30001,
                old_native_manifest_sha256=old['native_manifest_sha256'],
                new_native_manifest_sha256=native['pointer']['manifest']['sha256'],
                all_csv_bytes_equal=True, trace_records=rows))
        need(len(result['cases']) == 8, 'replay_exact_eight_completed_cases_required')
        result.update(analysis_complete=True, windows=136, samples=136 * 30001,
            all_csv_bytes_equal=True, old_analysis_manifest_sha256=OLD_MANIFEST,
            new_group_manifest_sha256=new_pointer['manifest']['sha256'], group_admission=proof,
            dependencies={name:sha((source / SCRIPTS / name).read_bytes()) for name in
                ('Seal-Server15Attempt.py', 'Analyze-Server15CanonicalStudy.py',
                 'all_span_local_evaluation.py', 'local_evaluation_group_state.py', 'main_evaluation_lineage.py')})
    except Exception:
        result['error'] = traceback.format_exc()
    (output / 'result.json').write_bytes((json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode())
    print(json.dumps({k:result.get(k) for k in ('analysis_complete', 'windows', 'all_csv_bytes_equal', 'error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--root-commit', required=True)
    parser.add_argument('--native-group-pointer', type=Path, required=True)
    parser.add_argument('--data-root', type=Path, default=DATA)
    parser.add_argument('--output', type=Path, required=True)
    raise SystemExit(main(parser.parse_args()))
