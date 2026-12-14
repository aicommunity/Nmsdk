"""Read retained Train payloads while preserving the original failed capture."""
from __future__ import annotations
import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

ROOT='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
CASES={f'am-11b4de07-{i}-01':f'axone_span200_c25pf_ns_hetero_s{s:02}_b2048' for i,s in ((189,4),(190,5))}
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value: raise RuntimeError(reason)


def read(path): return json.loads(Path(path).read_bytes())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def retained_input_bundle(gate,verify):
    # The original inner post-process snapshot does not exist after this
    # failure. Re-read what is present; never manufacture that missing record.
    bundle=gate/'external-inputs.bundle.json';packed=bundle.read_bytes()
    proof=verify(bundle,verify_originals=False)
    need(read(gate/'input-bundle-before.json')==read(gate/'input-bundle-after.json')==
        dict(proof,original_sources_rechecked=True),'capture_failed_reader_wrapper_bundle_checks_changed')
    declaration=dict(name='exact_input_bundle',path=str(bundle),bytes=len(packed),sha256=sha(bundle))
    need(read(gate/'gate-specification.json')['data_inputs']==[declaration],'capture_failed_reader_bundle_declaration_changed')
    capture=read(gate/'native-gate/data-inputs-before.json');roles=capture['descriptor']['roles']
    need(capture['source_bytes_unchanged'] is True and capture['staged_bytes_unchanged'] is True and
        capture['native_execution_attested'] is False and set(roles)=={'input0'},'capture_failed_reader_pre_input_snapshot')
    role=roles['input0']
    need(role['source_path']==str(bundle) and role['staged_name']=='exact_input_bundle' and
        role['bytes']==len(packed) and role['sha256']==sha(bundle) and
        (gate/'native-gate/native-inputs/exact_input_bundle').read_bytes()==packed,
        'capture_failed_reader_saved_staged_input_changed')
    need(not (gate/'native-gate/data-inputs-after.json').exists(),'capture_failed_reader_missing_post_snapshot_scope_changed')
    return dict(proof,saved_staged_copy_equal=True,original_wrapper_before_after_equal=True,
        original_inner_before_present=True,original_inner_after_present=False,
        full_original_inner_input_capture_verified=False)


def run(a):
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','capture_failed_reader_server15')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    from Scripts.StructTrain.TimeLearner import native_evidence
    from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify as verify_bundle
    from Scripts.StructTrain.AxoneTimeLearner.main_canonical_phase import require_phase
    seal=load('capture_failed_reader_seal',SDK/(SCRIPTS+'Seal-Server15Attempt.py'))
    data,_,_=seal.root_identity(DATA,ARCHIVE);pointer=data/'Seals'/a.attempt/'pointer.archive.json'
    output=a.output.resolve();need(not output.exists() and output.is_relative_to(data/'Experiments'),'capture_failed_reader_fresh_output')
    output.mkdir()
    result=dict(kind='axone_capture_failed_training_payload_analysis',schema_version=1,analysis_complete=False,
        native_execution_verified=False,original_native_failure_promoted=False,model_executed=False,
        new_training_performed=False,classification_evaluated=False,scientific_verdict=None,
        producer_sha256=sha(__file__),original_native_pointer=str(pointer),original_native_pointer_sha256=sha(pointer))
    try:
        args=argparse.Namespace(data_root=data,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=16*1024**3,maximum_files=20000)
        with contextlib.redirect_stdout(io.StringIO()): seal.verify(args)
        sealed=read(pointer);status=sealed['status'];gate=data/sealed['attempt_relative']
        need(sealed['attempt_relative']=='NativeChecks/'+a.attempt and status['role']=='native' and
            status['native_checks_passed'] is False and status['process_closure']=='bound_windows_job_closed',
            'capture_failed_reader_original_negative_required')
        process=read(gate/'native-gate/process/result.json');owner=read(gate/'native-gate/process/owned-process.json')
        ready=read(gate/'native-gate/process/capture-ready.json')
        need(process['execution']=='process_error' and process['validity']=='invalid_or_incomplete' and
            process['all_processes_closed'] is True and process['child_resumed'] is True and
            '[Errno 13] Permission denied:' in process['reason'] and process['reason'].endswith("capture-ready.json'") and
            not (gate/'native-gate/process/capture-ack.json').exists(),'capture_failed_reader_exact_failure_scope')
        need(ready==dict(kind='native_runtime_capture_ready',schema_version=2,pid=owner['pid'],
            creation_filetime=owner['creation_filetime']),'capture_failed_reader_retained_identity_changed')
        terminal=read(gate/'result.json');contract=read(gate/'source-protocol.json');case_id=CASES[a.attempt]
        selected='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+case_id
        need(terminal['complete'] is True and terminal['native_checks_passed'] is False and terminal['expected_cases']==1 and
            terminal['selected_test_id']==selected and selected in contract['expected_test_ids'] and
            contract['kind']=='axone_main_training_contract' and contract['protocol_id']=='P4-main-axone-training-v3',
            'capture_failed_reader_original_scope')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')) and
            tests[0].get('classname')+'.'+tests[0].get('name')==selected,'capture_failed_reader_xml_not_complete')
        runtime=read(gate/'runtime.json');closure=source_closure(SDK)
        need(Path(runtime['windows_source_root'])==SDK and closure==runtime['source_closure'] and
            closure['root']['head']==ROOT,'capture_failed_reader_frozen_sdk_changed')
        declared={}
        for r in contract['source_records']:
            name=r['workspace_path'];raw=(SDK/name).read_bytes().replace(b'\r\n',b'\n')
            need(name not in declared and len(raw)==r['canonical_lf_bytes'] and
                hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'capture_failed_reader_declared_source_changed')
            declared[name]=r
        for name in ('main_training_audit.py','Analyze-Server15CanonicalStudy.py'):
            need(SCRIPTS+name in declared,'capture_failed_reader_helper_undeclared')
        result['input_bundle']=retained_input_bundle(gate,verify_bundle)
        audit=load('capture_failed_training_audit',SDK/(SCRIPTS+'main_training_audit.py'))
        payloads=load('capture_failed_training_payloads',SDK/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        folder=gate/'native-gate/native/AxoneMainTraining'/case_id;study=read(folder/'study.json')
        records={r['path']:r for r in study['artifacts']}
        need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},
            'capture_failed_reader_payload_inventory')
        for r in records.values(): payloads.payload(folder,r)
        def raw(name):
            key=name if name in records else name+'.zlib';need(key in records,'capture_failed_reader_missing_payload:'+name)
            return payloads.payload(folder,records[key])
        def document(name): return json.loads(raw(name))
        def source_record(r):
            name=r['workspace_path'];need(name in declared and declared[name]==r,'capture_failed_reader_unregistered_input')
            return read(SDK/name)
        binding=read(SDK/(BASE+'P4/main-axone-training-index.json'))
        config=source_record(binding['configurations'][case_id]);condition=source_record(config['source_condition_record'])
        phase=read(gate/'canonical-phase-admission.json');phase_path=data/phase['phase_pointer']['archive_relative']
        need(require_phase(SDK,ROOT,data,case_id,phase_path,seal)==phase,'capture_failed_reader_canonical_phase_changed')
        corpus=source_record(condition['corpus_record']);case=audit.main_domain(config,condition,corpus)
        need(document('configuration.json')==config and document('input-condition.json')==condition and
            document('binding-index.json')==binding,'capture_failed_reader_native_inputs_changed')
        need(study['kind']=='axone_main_training_observation' and study['id']==case_id and study['complete'] is True and
            study['model_constructed'] is True and study['classification_evaluated'] is False and
            study['calibration_or_test_used_for_training'] is False and study['cold_graph_readback_equal'] is True and
            study['training_attestation_transferred'] is False and study['logger_system_mask']==4294967291 and
            study['logger_debug_enabled'] is True,'capture_failed_reader_study_scope')
        index=study['index'];need(0<len(index)<=case['maximum_presentations'] and
            all(r['id']==f'train{i}' and r['phase']=='Train' for i,r in enumerate(index)) and
            study['source_presentations']==study['finished_windows']==len(index),'capture_failed_reader_window_inventory')
        projected=output/'training-primary';projected.mkdir();negative=False
        for i,r in enumerate(index):
            rows,_=payloads.trace(payloads.payload(folder,r['trace']),corpus['target'],0.)
            value=json.loads(payloads.payload(folder,r['evidence']))
            negative=not(value['packet_preserved'] and value['evidence']['observation']['valid'])
            value['kind']='axone_managed_native_probe'
            (projected/f'probe{i}.json').write_text(json.dumps(value)+'\n',encoding='utf-8')
            fields=[k for k in payloads.FIELDS if k not in ('lt_decision','lt_output')]
            with (projected/f'probe{i}.csv').open('x',encoding='utf-8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
                writer.writerows({k:int(row[k]) if k=='tick' else row[k] for k in fields} for row in rows)
        training_raw=raw('training.json');training=json.loads(training_raw)
        need(training['training_complete']==study['training_complete'] and training['state']==study['training_state'] and
            training['reason']==study['training_reason'],'capture_failed_reader_training_summary_changed')
        (projected/'attempt.json').write_text(json.dumps(dict(training,physical_negative_observation=negative,saved_trials=len(index)))+'\n')
        comparison=output/'training-comparison';comparison.mkdir()
        checked=audit.audit_case(projected,case,comparison,native_evidence,canonical)
        reference=config['receiver_reference'];reference_path=data/reference['archive_relative']
        need(sha(reference_path)==reference['archive_sha256'],'capture_failed_reader_receiver_reference_changed')
        reference_checked=audit.audit_receiver_reference(read(reference_path),checked,canonical)
        archived=audit.audit_archive(document('learned-archive.json'),training_raw,checked,case,canonical)
        with contextlib.redirect_stdout(io.StringIO()): seal.verify(args)
        need(source_closure(SDK)==closure,'capture_failed_reader_source_changed_after_read')
        result.update(analysis_complete=True,case_id=case_id,training_payload_audit_complete=True,
            training={k:v for k,v in checked.items() if k not in ('initial_receiver','final_tree','final_receiver','final_identity')},
            archive=archived,receiver_reference=reference_checked,source_domain=case,full_native_index=index,
            original_process=process,original_native_status=status,source_manifest_sha256=sealed['manifest']['sha256'],
            scope='Complete saved Train/graph payload audit; original runtime capture failed. No native promotion, reconstruction, replay or classification.')
    except Exception: result['error']=traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','native_execution_verified','case_id','error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--attempt',choices=tuple(CASES),required=True)
    p.add_argument('--output',type=Path,required=True);return run(p.parse_args())


if __name__=='__main__': raise SystemExit(main())
