"""Check extended reader defaults on accepted native data without model execution."""
from __future__ import annotations
import argparse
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
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'preparation-root', 'archive-adapter', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--archive-adapter-sha256', required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    git = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    require(git.is_file(), 'shared_reader_profile_git_missing')
    os.environ['PATH'] = str(git.parent) + os.pathsep + os.environ.get('PATH', '')
    require(hashlib.sha256(args.archive_adapter.read_bytes()).hexdigest() == args.archive_adapter_sha256, 'shared_reader_adapter_changed')
    adapter = load(args.archive_adapter, 'm4_shared_reader_archive')
    archive_id = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
    data, _, _ = adapter.root_identity(args.data_root, archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_shared_reader_output_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_local_m4_shared_reader_analysis', 'schema_version': 1,
              'analysis_complete': False, 'model_executed': False, 'scientific_verdict': None,
              'local_m4_cpp_validated': False, 'classification_evaluated': False,
              'git_executable': str(git), 'git_sha256': hashlib.sha256(git.read_bytes()).hexdigest(),
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        prep = read(args.preparation_root / 'preparation.json')
        require(prep['complete'] is True and prep['root_commit'] == '16cca5aff627ba9de5fb33f0b1b0f77c42aa91d0', 'shared_reader_preparation_changed')
        source = args.preparation_root.resolve(strict=True)
        for name in ('Analyze-Server15CanonicalTraining.py', 'Analyze-Server15NativeProbeCost.py'):
            relative = 'Scripts/StructTrain/AxoneTimeLearner/' + name
            record = next(value for value in prep['source_records'] if value['workspace_path'] == relative)
            require(hashlib.sha256((source / relative).read_bytes()).hexdigest() == record['raw_sha256'], 'shared_reader_source_changed')
        native_pointer = data / 'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        analysis_pointer = data / 'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json'
        for pointer in (native_pointer, analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=archive_id, verify_pointer=pointer,
                                             maximum_bytes=8*1024**3, maximum_files=20000))
        native = read(native_pointer)
        require(native['manifest']['sha256'] == 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02'
                and read(analysis_pointer)['status']['analysis_complete'] is True, 'shared_reader_accepted_input_changed')
        old_analysis = data / read(analysis_pointer)['attempt_relative']
        old_result = read(old_analysis / 'result.json')
        gate = data / native['attempt_relative']
        runtime = read(gate / 'runtime.json')
        sdk = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(sdk))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence as auditor
        require(source_closure(sdk) == runtime['source_closure'], 'shared_reader_baseline_sdk_changed')
        helper = load(source / 'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalTraining.py', 'm4_shared_training_reader')
        case = {'id': 'span25_c25pf_ns_b128', 'frequency_hz': 20000,
                'historical_recipe': 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/historical-patterns/span25ms.json',
                'receiver': {'channel_capacity_f': 25e-12}}
        projection = output / 'default-replay'
        projection.mkdir()
        actual = helper.audit_case(old_analysis / 'training-primary', case, source, projection, auditor, canonical, (0., .01, .0001))
        require(actual == old_result['training'] and actual['exact'] is True and actual['presentations'] == 14,
                'shared_reader_defaults_differ_from_accepted_full_audit')
        negatives = []
        for name, extras in (('wrong_initial_delay', {'initial_delay_ticks': [41, 40, 40, 40]}),
                             ('wrong_normalization_domain', {'maximum_synapses': 1})):
            target = output / name
            target.mkdir()
            try:
                helper.audit_case(old_analysis / 'training-primary', dict(case, **extras), source, target, auditor, canonical, (0., .01, .0001))
            except RuntimeError as error:
                negatives.append({'id': name, 'rejected': True, 'reason': str(error)})
            else:
                raise RuntimeError('shared_reader_false_scope_accepted:' + name)
        require(source_closure(sdk) == runtime['source_closure'], 'shared_reader_changed_baseline_sdk')
        result.update(analysis_complete=True, original_native_manifest_sha256=native['manifest']['sha256'],
                      original_analysis_manifest_sha256=read(analysis_pointer)['manifest']['sha256'],
                      actual_training_windows=14, actual_samples=14*30001, old_result_equal=True,
                      legacy_training=actual, rejected_controls=negatives,
                      scope='Exact replay of the accepted canonical training audit with unchanged defaults. No new neural calculation, local-M4 experiment or Cal/Test.')
    except Exception:
        result['failure'] = traceback.format_exc()
    shutil.copyfile(Path(__file__), output / 'producer.py')
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
