"""Replay the P6 calibration checker on original closed data; no neural calculation."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import traceback


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'preparation-root', 'archive-adapter', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--archive-adapter-sha256', required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    git = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    require(git.is_file(), 'm4_cal_reader_profile_git_missing')
    os.environ['PATH'] = str(git.parent) + os.pathsep + os.environ.get('PATH', '')
    require(hashlib.sha256(args.archive_adapter.read_bytes()).hexdigest() == args.archive_adapter_sha256, 'm4_cal_reader_adapter_changed')
    adapter = load(args.archive_adapter, 'm4_cal_reader_archive')
    archive_id = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
    data, _, _ = adapter.root_identity(args.data_root, archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'm4_cal_reader_fresh_output_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_local_m4_evaluation_reader_analysis', 'schema_version': 1, 'analysis_complete': False,
              'model_executed': False, 'new_p5_or_p6_native_execution': False, 'scientific_verdict': None,
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        source = args.preparation_root.resolve(strict=True)
        declaration = read(source / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-local-m4-evaluation-source-v1.json')
        require(declaration['kind'] == 'axone_local_m4_evaluation_source_declaration' and declaration['model_execution_allowed'] is False,
                'm4_cal_reader_source_declaration_changed')
        for record in declaration['source_records']:
            raw = (source / record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'], 'm4_cal_reader_source_changed')
        native_pointer = data / 'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        audit_pointer = data / 'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json'
        for pointer in (native_pointer, audit_pointer):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=archive_id, verify_pointer=pointer,
                                             maximum_bytes=8*1024**3, maximum_files=20000))
        native, audit = read(native_pointer), read(audit_pointer)
        require(native['manifest']['sha256'] == 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02'
                and audit['status']['analysis_complete'] is True, 'm4_cal_reader_original_closed_data_required')
        gate = data / native['attempt_relative']
        runtime = read(gate / 'runtime.json')
        sdk = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(sdk))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        require(source_closure(sdk) == runtime['source_closure'], 'm4_cal_reader_original_sdk_changed')
        scripts = source / 'Scripts/StructTrain/AxoneTimeLearner'
        checker = load(scripts / 'Analyze-Server15LocalM4Evaluation.py', 'm4_cal_reader_checker')
        codec = load(scripts / 'Analyze-Server15CanonicalStudy.py', 'm4_cal_reader_codec')
        folder = gate / 'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        study = read(folder / 'study.json')
        records = {record['path']: record for record in study['artifacts']}
        calibration = json.loads(codec.payload(folder, records['calibration.json.zlib']))
        corpus = read(sdk / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/common-inputs-v1/span25_f20000.json')
        rows = {row['id']: row for row in [corpus['target'], *corpus['calibration_foils']]}
        measured, corrections = [], []
        for record in study['index']:
            if record['phase'] not in ('Characterization', 'Candidate', 'Confirmation'):
                continue
            observation = json.loads(codec.payload(folder, record['observation']))
            physical = json.loads(codec.payload(folder, record['physical']))
            actual, _ = codec.recognition(codec.payload(folder, record['trace']), observation, rows[record['corpus_id']], canonical)
            effective, correction = codec.window_threshold_record(record, physical, calibration, True)
            if correction is not None:
                corrections.append(correction)
            actual.update(id=effective['id'], phase=effective['phase'], threshold=effective['threshold'])
            measured.append(actual)
        require(len(measured) == 51 and len(corrections) == 1 and corrections[0]['id'] == 'cal16', 'm4_cal_reader_original_window_inventory_changed')
        replay = checker.audit_calibration(calibration, measured, study['evaluation_threshold'])
        require(replay['confirmed'] is True and replay['threshold'] == study['evaluation_threshold'], 'm4_cal_reader_golden_outcome_changed')
        bad = copy.deepcopy(calibration)
        bad['proposal']['foil_maximum_full'] += .001
        try:
            checker.audit_calibration(bad, measured, study['evaluation_threshold'])
        except RuntimeError as error:
            rejected = str(error)
        else:
            raise RuntimeError('m4_cal_reader_false_measurement_accepted')
        # Exact zero-gap boundary: an explicitly synthetic arithmetic control,
        # not another measured condition. Equal extrema admit no strict split.
        equal_gap = copy.deepcopy(measured[:17])
        target = next(row for row in equal_gap if row['target'])
        foil = next(row for row in equal_gap if not row['target'])
        foil['maximum_full'] = target['maximum_inside']
        no_gap = copy.deepcopy(calibration)
        no_gap.update(state='NoMeasuredGap', calibration_complete=False, expected_current_threshold=1.,
                      proposed_threshold=None, threshold_edit={}, candidate_assessment={}, fresh_confirmation_assessment={},
                      requested_presentations=17, actual_presentations=17, completed_observations=17)
        no_gap['external_observation_index'] = no_gap['external_observation_index'][:17]
        no_gap['proposal'].update(foil_maximum_full=target['maximum_inside'], lower_bound=target['maximum_inside'],
                                  upper_bound=target['maximum_inside'], threshold=None)
        no_gap_result = checker.audit_calibration(no_gap, equal_gap, 1.)
        require(no_gap_result['confirmed'] is False and no_gap_result['state'] == 'NoMeasuredGap', 'm4_cal_reader_equal_gap_accepted')
        require(source_closure(sdk) == runtime['source_closure'], 'm4_cal_reader_changed_original_sdk')
        result.update(analysis_complete=True, actual_raw_windows=51, actual_raw_samples=51*30001,
                      original_native_manifest_sha256=native['manifest']['sha256'], original_analysis_manifest_sha256=audit['manifest']['sha256'],
                      golden_calibration=replay, original_boundary_corrections=corrections,
                      rejected_false_measurement=rejected, synthetic_equal_gap_control=no_gap_result,
                      scope='Original 51 calibration windows only; the exact original cal16 correction is scoped to its closed manifest. New evaluator rejects such corrections. No new neural calculation or new holdout evaluation.')
    except Exception:
        result['failure'] = traceback.format_exc()
    shutil.copyfile(Path(__file__), output / 'producer.py')
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
