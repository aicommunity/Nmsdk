"""Audit one closed main AX training archive, without executing a model."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET


def need(value,reason):
    if not value:raise RuntimeError(reason)


def digest(raw):return hashlib.sha256(raw).hexdigest()


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def read(path):return json.loads(path.read_bytes())


def registered_codec(source,contract,declared,producer_root,registration_bin):
    """Explicit auxiliary-reader provenance, preserving the original contract.

    Only the known omitted codec in e050760b is eligible. Its bytes were
    already present in the frozen published source captured by Native.
    This does not claim that its inventory entry existed in that protocol.
    """
    compiled='e050760b62cd60c53e6b5825ca2ebc2e5ec919af'
    scripts='Scripts/StructTrain/AxoneTimeLearner/'
    path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/reader-dependency-registration/e050760b-canonical-v1.json'
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    need(all(isinstance(v,str) and re.fullmatch('[0-9a-f]{40}',v) for v in (producer_root,registration_bin)),
        'main_training_auxiliary_exact_commits_required')
    def published(repo,commit,name):return subprocess.check_output([git,'-C',str(repo),'show',commit+':'+name],creationflags=0x08000000)
    need(published(source,producer_root,scripts+Path(__file__).name)==Path(__file__).read_bytes(),
        'main_training_auxiliary_reader_not_published')
    raw=published(source/'Bin',registration_bin,path);registration=json.loads(raw)
    need(registration['compiled_root_commit']==compiled and source.name==compiled[:8] and
        contract['protocol_id']=='P4-main-axone-training-v3' and registration['native_protocol_modified'] is False and
        registration['original_reader_failure_promoted'] is False and registration['models_executed_by_registration'] is False and
        registration['scientific_inputs_changed'] is False,'main_training_wrong_codec_registration')
    dependency=registration['dependency'];name=dependency['workspace_path']
    need(name==scripts+'Analyze-Server15CanonicalStudy.py' and name not in declared,
        'main_training_auxiliary_scope_is_only_the_omitted_codec')
    code=(source/name).read_bytes()
    need(code==published(source,compiled,name) and len(code)==dependency['bytes'] and digest(code)==dependency['sha256'],
        'main_training_registered_frozen_codec_changed')
    return dict(kind='axone_main_auxiliary_analysis_producer',schema_version=1,
        root_commit=producer_root,workspace_path=scripts+Path(__file__).name,
        bytes=Path(__file__).stat().st_size,sha256=digest(Path(__file__).read_bytes()),
        registration_bin_commit=registration_bin,registration_workspace_path=path,
        registration_bytes=len(raw),registration_sha256=digest(raw),dependency=dependency,
        original_native_protocol_modified=False,original_failure_promoted=False)


def analyze(data,pointer,archive_id,adapter,output,projection_root=None,producer_root=None,registration_bin=None):
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    data,_,_=adapter.root_identity(data,archive_id);output=output.resolve()
    need(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_main_training_analysis_required')
    output.mkdir();result={'kind':'axone_main_training_analysis','schema_version':1,'analysis_complete':False,
        'model_executed':False,'native_execution_verified':False,'scientific_verdict':None,
        'classification_evaluated':False,'producer_sha256':digest(Path(__file__).read_bytes())}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=archive_id,verify_pointer=pointer,
            maximum_bytes=16*1024**3,maximum_files=20000))
        sealed=read(pointer);status=sealed['status'];process=status.get('process_evidence',{})
        need(status['role']=='native' and status['complete'] is True and status['native_checks_passed'] is True and
            status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed' and
            process.get('runtime_provenance')=='loaded_files_captured' and process.get('cooperative_capture')=='completed',
            'main_training_closed_captured_native_required')
        gate=data/sealed['attempt_relative'];terminal=read(gate/'result.json');contract=read(gate/'source-protocol.json')
        selected=terminal['selected_test_id'];expected_prefix='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'
        need(terminal['complete'] is True and terminal['native_checks_passed'] is True and terminal['expected_cases']==1 and
            isinstance(selected,str) and selected.startswith(expected_prefix) and selected in contract['expected_test_ids'] and
            contract['kind']=='axone_main_training_contract' and contract['protocol_id'] in ('P4-main-axone-training-v2','P4-main-axone-training-v3') and
            contract['runtime_execution_allowed'] is True,'main_training_wrong_gate_scope')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')) and
            tests[0].get('classname')+'.'+tests[0].get('name')==selected,'main_training_xml_inventory')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence
        need(source_closure(source)==runtime['source_closure'],'main_training_frozen_sdk_changed')
        declared={}
        for record in contract['source_records']:
            name=record['workspace_path'];need(name not in declared,'main_training_duplicate_source_record')
            raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
            need(len(raw)==record['canonical_lf_bytes'] and digest(raw)==record['canonical_lf_sha256'],'main_training_declared_source_changed')
            declared[name]=record
        scripts='Scripts/StructTrain/AxoneTimeLearner/';base='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
        need(all(scripts+n in declared for n in ('Analyze-Server15MainTraining.py','main_training_audit.py')),
            'main_training_reader_not_preregistered')
        need((producer_root is None)==(registration_bin is None),'main_training_auxiliary_arguments_required_together')
        if producer_root is not None:
            result['auxiliary_analysis_producer']=registered_codec(source,contract,declared,producer_root,registration_bin)
        else:
            need(scripts+'Analyze-Server15CanonicalStudy.py' in declared,'main_training_reader_not_preregistered')
        if (gate/'external-inputs.bundle.json').exists():
            need(scripts+'native_input_bundle.py' in declared, 'main_training_bundle_reader_not_preregistered')
            from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
            result['input_bundle'] = verify_gate(gate)
        if producer_root is None:
            need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==(source/(scripts+Path(__file__).name)).read_bytes().replace(b'\r\n',b'\n'),
                'main_training_reader_differs_from_declared_source')
        audit=load('main_training_audit_reader',source/(scripts+'main_training_audit.py'))
        payloads=load('main_training_payload_reader',source/(scripts+'Analyze-Server15CanonicalStudy.py'))
        case_id=selected[len(expected_prefix):]
        need(case_id and '/' not in case_id and '\\' not in case_id and '..' not in case_id,'main_training_case_path')
        folder=gate/'native-gate/native/AxoneMainTraining'/case_id;study=read(folder/'study.json')
        records={r['path']:r for r in study['artifacts']}
        need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},'main_training_payload_inventory')
        for record in records.values():payloads.payload(folder,record)
        def raw(name):
            key=name if name in records else name+'.zlib';need(key in records,'main_training_missing_payload:'+name)
            return payloads.payload(folder,records[key])
        def document(name):return json.loads(raw(name))
        def source_record(record):
            name=record['workspace_path'];need(name in declared and declared[name]==record,'main_training_unregistered_condition')
            return read(source/name)
        binding=read(source/(base+'P4/main-axone-training-index.json'))
        config=source_record(binding['configurations'][case_id]);condition=source_record(config['source_condition_record'])
        if contract['protocol_id']=='P4-main-axone-training-v3':
            from Scripts.StructTrain.AxoneTimeLearner.main_canonical_phase import require_phase
            phase_file=gate/'canonical-phase-admission.json'
            heterogeneous=condition['initial_state']['seed_index'] is not None
            need(phase_file.exists()==heterogeneous,'main_training_canonical_phase_admission_scope')
            phase_path=data/read(phase_file)['phase_pointer']['archive_relative'] if heterogeneous else None
            admitted=require_phase(source,runtime['source_closure']['root']['head'],data,case_id,phase_path,adapter)
            need(not heterogeneous or admitted==read(phase_file),'main_training_canonical_phase_admission_changed')
        corpus=source_record(condition['corpus_record']);case=audit.main_domain(config,condition,corpus)
        need(document('configuration.json')==config and document('input-condition.json')==condition and
            document('binding-index.json')==binding,'main_training_native_config_changed')
        need(study['kind']=='axone_main_training_observation' and study['id']==case_id and study['complete'] is True and
            study['model_constructed'] is True and study['classification_evaluated'] is False and
            study['calibration_or_test_used_for_training'] is False and study['cold_graph_readback_equal'] is True and
            study['training_attestation_transferred'] is False and study['logger_system_mask']==4294967291 and
            study['logger_debug_enabled'] is True,'main_training_study_incomplete_or_scope_changed')
        index=study['index'];need(0<len(index)<=case['maximum_presentations'] and
            all(r['id']==f'train{i}' and r['phase']=='Train' for i,r in enumerate(index)), 'main_training_window_inventory')
        need(study['source_presentations']==study['finished_windows']==len(index),'main_training_actual_source_count')
        workspace=output
        if projection_root is not None:
            sys.path.insert(0,str(source/scripts))
            from main_analysis_storage import workspace as projection_workspace
            workspace=projection_workspace(data,projection_root,pointer,output)
            result['temporary_projection']={'path':str(workspace),'reconstructible_from_retained_native':True,
                'removed_by_reader':False,'cleanup_requires_closed_job_and_verified_archives':True}
        projected=workspace/'training-primary';projected.mkdir();negative=False
        for i,record in enumerate(index):
            primary=payloads.payload(folder,record['trace']);value=json.loads(payloads.payload(folder,record['evidence']))
            rows,_=payloads.trace(primary,corpus['target'],0.)
            negative=not(value['packet_preserved'] and value['evidence']['observation']['valid'])
            # Format projection only. Original payload hashes remain in index.
            value['kind']='axone_managed_native_probe'
            (projected/f'probe{i}.json').write_text(json.dumps(value)+'\n',encoding='utf-8')
            fields=[k for k in payloads.FIELDS if k not in ('lt_decision','lt_output')]
            with (projected/f'probe{i}.csv').open('x',encoding='utf-8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
                writer.writerows({k:int(row[k]) if k=='tick' else row[k] for k in fields} for row in rows)
        training_raw=raw('training.json');training=json.loads(training_raw)
        need(training['training_complete']==study['training_complete'] and training['state']==study['training_state'] and
            training['reason']==study['training_reason'],'main_training_summary_disagrees')
        projected_report=dict(training,physical_negative_observation=negative,saved_trials=len(index))
        (projected/'attempt.json').write_text(json.dumps(projected_report)+'\n',encoding='utf-8')
        comparison=workspace/'training-comparison';comparison.mkdir()
        checked=audit.audit_case(projected,case,comparison,native_evidence,canonical)
        reference=config['receiver_reference'];reference_path=data/reference['archive_relative']
        need(digest(reference_path.read_bytes())==reference['archive_sha256'],'main_receiver_reference_changed')
        reference_checked=audit.audit_receiver_reference(read(reference_path),checked,canonical)
        archived=audit.audit_archive(document('learned-archive.json'),training_raw,checked,case,canonical)
        result.update(analysis_complete=True,native_execution_verified=True,case_id=case_id,
            input_manifest_sha256=sealed['manifest']['sha256'],input_native_pointer=str(pointer),
            training={k:v for k,v in checked.items() if k not in ('initial_receiver','final_tree','final_receiver','final_identity')},
            archive=archived,receiver_reference=reference_checked,
            source_domain=case,full_native_index=index,
            scope='Independent Train/graph audit only; native cold import is not an independent classification replay. Negative closed training is retained.')
    except Exception:result.update(error=traceback.format_exc())
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','native_execution_verified','case_id','error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','output'):p.add_argument('--'+name,required=True,type=Path)
    for name in ('archive-id','archive-adapter-sha256'):p.add_argument('--'+name,required=True)
    p.add_argument('--projection-root',type=Path)
    p.add_argument('--producer-root-commit');p.add_argument('--registration-bin-commit')
    a=p.parse_args();sys.dont_write_bytecode=True
    need(digest(a.archive_adapter.read_bytes())==a.archive_adapter_sha256,'main_training_archive_adapter_changed')
    return analyze(a.data_root,a.gate_pointer,a.archive_id,load('main_training_archive_adapter',a.archive_adapter),a.output,a.projection_root,
        a.producer_root_commit,a.registration_bin_commit)


if __name__=='__main__':raise SystemExit(main())
