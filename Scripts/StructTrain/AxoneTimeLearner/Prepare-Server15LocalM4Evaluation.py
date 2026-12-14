"""Bind actual closed P5 archives for prospective evaluation; no model execution."""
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
    for name in ('data-root', 'native-pointer', 'analysis-pointer', 'source-root', 'archive-adapter', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    git = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    require(git.is_file(), 'evaluation_profile_git_missing')
    os.environ['PATH'] = str(git.parent) + os.pathsep + os.environ.get('PATH', '')
    require(hashlib.sha256(args.archive_adapter.read_bytes()).hexdigest() == args.archive_adapter_sha256, 'evaluation_binding_adapter_changed')
    adapter = load(args.archive_adapter, 'm4_evaluation_binding_archive')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_evaluation_binding_output_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_local_m4_evaluation_preparation', 'schema_version': 1, 'analysis_complete': False,
              'model_executed': False, 'scientific_verdict': None, 'native_execution_started': False,
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        for pointer in (args.native_pointer, args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id, verify_pointer=pointer,
                                             maximum_bytes=8*1024**3, maximum_files=20000))
        native, audit = read(args.native_pointer), read(args.analysis_pointer)
        require(native['status']['role'] == 'native' and native['status']['native_checks_passed'] is True
                and native['status']['process_closure'] == 'bound_windows_job_closed'
                and native['status']['process_evidence']['runtime_provenance'] == 'loaded_files_captured'
                and native['status']['process_evidence']['cooperative_capture'] == 'completed'
                and audit['status']['role'] == 'analysis' and audit['status']['analysis_complete'] is True,
                'evaluation_binding_requires_closed_native_and_analysis')
        gate = data / native['attempt_relative']
        contract = read(gate / 'source-protocol.json')
        analysis = read(data / audit['attempt_relative'] / 'result.json')
        require(contract['kind'] == 'axone_local_m4_training_contract' and contract['protocol_id'] == 'P5-local-m4-training-v4'
                and analysis['kind'] == 'axone_local_m4_training_analysis' and analysis['analysis_complete'] is True
                and analysis['native_manifest_sha256'] == native['manifest']['sha256'], 'evaluation_binding_wrong_training_scope')
        source = args.source_root.resolve(strict=True)
        declaration_path = source / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-local-m4-evaluation-source-v4.json'
        declaration = read(declaration_path)
        require(declaration['kind'] == 'axone_local_m4_evaluation_source_declaration'
                and declaration['model_execution_allowed'] is False, 'evaluation_binding_source_declaration_required')
        for record in declaration['source_records']:
            raw = (source / record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'],
                    'evaluation_binding_source_changed')
        generator = load(source / 'Scripts/StructTrain/AxoneTimeLearner/generate_local_m4_evaluation_contract.py', 'm4_evaluation_generator')
        codec = load(source / 'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py', 'm4_evaluation_codec')
        require([case['id'] for case in analysis['conditions']] == generator.IDS, 'evaluation_binding_incomplete_training_inventory')
        conditions = {case['id']: case for case in analysis['conditions']}
        rows = []
        for name in generator.IDS:
            folder = gate / 'native-gate/native/AxoneLocalM4' / name
            study = read(folder / 'study.json')
            require(study['complete'] is True and study['id'] == name, 'evaluation_binding_incomplete_training_case')
            records = {record['path']: record for record in study['artifacts']}
            condition = records['condition.json']
            prior_raw = codec.payload(folder, condition)
            current = source / generator.P5 / (name + '.json')
            require(prior_raw == current.read_bytes(), 'evaluation_binding_changed_training_condition')
            case = json.loads(prior_raw)

            def entry(filename):
                record = records[filename]
                raw = codec.payload(folder, record)
                value = dict(record, data_relative_path=(folder / record['path']).relative_to(data).as_posix())
                return value, raw

            archive_record, archive_raw = entry('evaluation-source-archive.json.zlib')
            report_record, report_raw = entry('training.json.zlib')
            report = json.loads(report_raw)
            require(report['training_complete'] is conditions[name]['exact'] and report['state'] == conditions[name]['state']
                    and report['actual_presentations'] == conditions[name]['presentations'], 'evaluation_binding_training_claim_mismatch')
            rows.append({'id': name, 'method': case['method'], 'role': case['role'],
                         'condition_sha256': hashlib.sha256(prior_raw).hexdigest(),
                         'training_complete': report['training_complete'], 'training_state': report['state'],
                         'training_presentations': report['actual_presentations'],
                         'archive': archive_record, 'training_report': report_record})
        value = {'kind': 'axone_local_m4_evaluation_inputs', 'schema_version': 1,
                 'training_protocol_id': contract['protocol_id'], 'parent_analysis_complete': True,
                 'native_pointer_relative': args.native_pointer.resolve().relative_to(data).as_posix(),
                 'analysis_pointer_relative': args.analysis_pointer.resolve().relative_to(data).as_posix(),
                 'native_manifest_sha256': native['manifest']['sha256'], 'analysis_manifest_sha256': audit['manifest']['sha256'],
                 'corpus_sha256': hashlib.sha256((source / generator.P5 / 'corpus.json').read_bytes()).hexdigest(),
                 'cases': rows, 'model_executed': False, 'requires_git_publication_before_execution': True}
        destination = output / 'training-inputs.json'
        destination.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        result.update(analysis_complete=True, bound_conditions=len(rows), native_manifest_sha256=native['manifest']['sha256'],
                      analysis_manifest_sha256=audit['manifest']['sha256'],
                      source_declaration_sha256=hashlib.sha256(declaration_path.read_bytes()).hexdigest(),
                      bound_input_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                      intended_workspace_path=generator.INPUTS, runnable_contract_created=False)
    except Exception:
        result['failure'] = traceback.format_exc()
    shutil.copyfile(Path(__file__), output / 'producer.py')
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
