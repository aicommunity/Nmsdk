"""Read the ten closed 3aa9e3c8 Train records; never retry Train or invent an archive.

The original Native failure remains a failure. This independent reader can
verify saved measurements and physical identities, not the missing final export
or its cold import. Projections are lossless temporary reader inputs on E:.
"""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

ROOT='3aa9e3c8ebc56b260fca210c4076527e9ba30e98'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3aa9e3c8')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GROUP='Experiments/main-native-3aa9e3c8-c00-01'

def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module
def write(p,value):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def analyze(output):
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    output=output.resolve();need(output.parent==DATA/'Reviews' and not output.exists(),'fresh_interrupted_p4_reader_output')
    need(shutil.disk_usage(DATA).free>=68*1024**3,'reader_disk_preflight')
    output.mkdir()
    result=dict(kind='axone_interrupted_p4_training_readback',schema_version=1,analysis_complete=False,
        root_commit=ROOT,models_executed=False,new_training=False,original_native_failure_accepted=False,
        missing_final_archive_reconstructed=False,cold_import_verified=False,classification_evaluated=False,
        scientific_verdict=None,producer=rec(Path(__file__)),cases=[])
    try:
        os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
        sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence
        audit=load('interrupted_p4_audit',SDK/SCRIPTS/'main_training_audit.py')
        codec=load('interrupted_p4_codec',SDK/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        seal=load('interrupted_p4_seal',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        seal.root_identity(DATA,ARCHIVE)
        group=read(DATA/GROUP/'result.json');run=read(DATA/GROUP/'group-run.json')
        need(group['root_commit']==ROOT and group['finished'] is True and group['native_group_complete'] is False
            and group['all_owned_worker_jobs_closed'] is True and len(group['cases'])==10
            and run['all_owned_worker_jobs_closed'] is True and run['all_workers_completed'] is False
            and run['stop_reason'] is None,'exact_closed_negative_group')
        need(set(run['workers'])==set(group['cases']),'group_worker_inventory')
        closure=source_closure(SDK);need(closure['root']['head']==ROOT,'frozen_source_root')
        index=read(SDK/BASE/'P4/main-axone-training-index.json');intervals=[]
        for case_id,item in group['cases'].items():
            outer=run['workers'][case_id]
            need(outer['validity']=='valid' and outer['execution']=='process_error' and outer['returncode']==1
                and outer['all_processes_closed'] is True and outer['descendants_terminated'] is False,'outer_worker_not_naturally_closed')
            pointer=DATA/'Seals'/item['attempt_id']/'pointer.archive.json'
            with redirect_stdout(io.StringIO()):
                seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,
                    maximum_bytes=16*1024**3,maximum_files=20000))
            sealed=read(pointer);status=sealed['status'];gate=DATA/sealed['attempt_relative']
            need(status['native_checks_passed'] is False and status['validity']=='valid'
                and status['process_closure']=='bound_windows_job_closed'
                and status['process_evidence']['runtime_provenance']=='loaded_files_captured'
                and status['process_evidence']['cooperative_capture']=='completed','closed_captured_native_failure')
            runtime=read(gate/'runtime.json');need(runtime['source_closure']==closure,'native_source_changed')
            protocol=read(gate/'source-protocol.json');need(protocol['protocol_id']=='P4-main-axone-training-v3','original_protocol')
            declared={r['workspace_path']:r for r in protocol['source_records']}
            need(len(declared)==len(protocol['source_records']),'duplicate_declared_source')
            for name,r in declared.items():
                raw=(SDK/name).read_bytes().replace(b'\r\n',b'\n')
                need(len(raw)==r['canonical_lf_bytes'] and sha(raw)==r['canonical_lf_sha256'],'declared_source_changed:'+name)
            terminal=read(gate/'result.json')
            need(terminal['selected_test_id']=='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+case_id,'native_case_identity')
            failures=list(ET.parse(gate/'native-gate/native.xml').iter('failure'))
            failure='invalid_axone_lineage: source_input_fingerprint_sha256'
            need(len(failures)==1 and failure in failures[0].get('message',''),'exact_post_train_failure')
            process=read(gate/'native-gate/process/result.json')
            need(process['all_processes_closed'] is True and process['descendants_terminated'] is False
                and process['returncode']==1,'native_job_closure')
            intervals.append([int(process['process_times'][k])for k in ('creation_filetime','exit_filetime')])
            folder=gate/'native-gate/native/AxoneMainTraining'/case_id;study=read(folder/'study.json')
            artifacts={r['path']:r for r in study['artifacts']}
            need(len(artifacts)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*artifacts}
                and study['complete'] is False and study['failure']==failure and study['model_constructed'] is True
                and study['classification_evaluated'] is False and study['calibration_or_test_used_for_training'] is False,
                'original_negative_study_scope')
            def payload(name):
                keys=[n for n in (name,name+'.zlib')if n in artifacts];need(len(keys)==1,'missing_payload:'+name)
                return codec.payload(folder,artifacts[keys[0]])
            for a in artifacts.values():codec.payload(folder,a)
            config=read(SDK/index['configurations'][case_id]['workspace_path'])
            condition=read(SDK/config['source_condition_record']['workspace_path']);corpus=read(SDK/condition['corpus_record']['workspace_path'])
            for record in (index['configurations'][case_id],config['source_condition_record'],condition['corpus_record']):
                need(declared.get(record['workspace_path'])==record,'unregistered_input_record')
            need(json.loads(payload('configuration.json'))==config and json.loads(payload('input-condition.json'))==condition
                and json.loads(payload('binding-index.json'))==index,'native_input_changed')
            domain=audit.main_domain(config,condition,corpus);windows=study['index']
            need(0<len(windows)<=domain['maximum_presentations'] and study['source_presentations']==study['finished_windows']==len(windows)
                and all(v['id']=='train'+str(i) and v['phase']=='Train' for i,v in enumerate(windows)),'saved_window_inventory')
            need(not any(n in artifacts for n in ('learned-archive.json','learned-archive.json.zlib')),'unexpected_final_archive')
            projection=output/case_id;projection.mkdir();negative=False
            for i,v in enumerate(windows):
                raw=codec.payload(folder,v['trace']);capture=json.loads(codec.payload(folder,v['evidence']))
                rows,_=codec.trace(raw,corpus['target'],0.)
                negative=not(capture['packet_preserved'] and capture['evidence']['observation']['valid'])
                capture['kind']='axone_managed_native_probe';write(projection/f'probe{i}.json',capture)
                fields=[k for k in codec.FIELDS if k not in ('lt_decision','lt_output')]
                with (projection/f'probe{i}.csv').open('x',encoding='utf-8',newline='')as f:
                    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
                    writer.writerows({k:int(row[k])if k=='tick' else row[k] for k in fields}for row in rows)
            training_raw=payload('training.json');training=json.loads(training_raw)
            need(training['training_complete']==study['training_complete'] and training['state']==study['training_state']
                and training['reason']==study['training_reason'],'training_summary_disagreement')
            write(projection/'attempt.json',dict(training,physical_negative_observation=negative,saved_trials=len(windows)))
            checked_out=projection/'comparison';checked_out.mkdir()
            checked=audit.audit_case(projection,domain,checked_out,native_evidence,canonical)
            reference=DATA/config['receiver_reference']['archive_relative']
            need(sha(reference.read_bytes())==config['receiver_reference']['archive_sha256'],'receiver_reference_changed')
            audit.audit_receiver_reference(read(reference),checked,canonical)
            # Retain exact observed identities as recovery inputs, with their real
            # provenance. These are not an exported model or a dynamic checkpoint.
            write(projection/'observed-physical-identities.json',{k:checked[k]for k in
                ('initial_receiver','final_tree','final_receiver','final_identity','final_parameters')})
            result['cases'].append(dict(case_id=case_id,attempt_id=item['attempt_id'],native_pointer=rec(pointer),
                native_manifest_sha256=sealed['manifest']['sha256'],study=rec(folder/'study.json'),training_report_raw_sha256=sha(training_raw),
                saved_windows=len(windows),saved_samples=len(windows)*30001,training_state=checked['state'],
                observed_exact=checked['exact'],final_revision=checked['final_revision'],final_parameters=checked['final_parameters'],
                final_identities=rec(projection/'observed-physical-identities.json'),missing_final_archive=True,
                source_input_fingerprint_sha256=condition['input_fingerprint_sha256'],primary_claim=item['claim_record'],
                original_failure=failure,outer_job=outer['job_name'],native_job=process['job_name']))
        need(source_closure(SDK)==closure,'source_changed_during_reader')
        result.update(analysis_complete=True,group_id=group['group_id'],group_result=rec(DATA/GROUP/'result.json'),
            group_run=rec(DATA/GROUP/'group-run.json'),native_intervals_filetime=intervals,
            all_ten_native_processes_overlapped=max(v[0]for v in intervals)<min(v[1]for v in intervals),
            total_saved_windows=sum(v['saved_windows']for v in result['cases']),source_closure=closure,
            reader_dependencies=[rec(p)for p in (SDK/SCRIPTS/'main_training_audit.py',SDK/SCRIPTS/'Analyze-Server15CanonicalStudy.py',
                SDK/SCRIPTS/'Seal-Server15Attempt.py')],
            scope='Saved Train evidence only. Failed Native is not accepted. No final exported model or cold import is attested.')
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result)
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','total_saved_windows','error')}))
    return 0 if result['analysis_complete']else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    raise SystemExit(analyze(p.parse_args().output))
