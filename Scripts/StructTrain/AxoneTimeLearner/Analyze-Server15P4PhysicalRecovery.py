"""Independently audit all ten reconstructed physical archives, never Train.

The saved original training audit and failed Native keep their identities.
Only the reconstructed graph/export/import has a new successful Native.
"""
import argparse
import copy
from contextlib import redirect_stdout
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
from types import SimpleNamespace

def need(v,reason):
    if not v:raise RuntimeError(reason)
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def analyze(a):
    source=a.source_root.resolve(strict=True);data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');out=a.output.resolve()
    need(socket.gethostname().upper()=='AQUA3060'and out.parent==data/'Experiments'and not out.exists(),'fresh_server15_physical_audit')
    out.mkdir();result=dict(kind='axone_main_physical_recovery_analysis',schema_version=1,analysis_complete=False,
        new_training=False,original_native_failure_promoted=False,model_executed_by_reader=False,
        classification_evaluated=False,scientific_matrix_complete=False,scientific_verdict=None,
        producer_sha256=sha(Path(__file__).read_bytes()),cases=[])
    try:
        sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
        os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
        from Scripts.StructTrain.AxoneTimeLearner import main_physical_recovery as r
        from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify as verify_bundle
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_identity
        seal=r.load_seal(source)
        with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=data,archive_id=r.ARCHIVE,verify_pointer=a.gate_pointer,
            maximum_bytes=2*1024**3,maximum_files=20000))
        pointer=read(a.gate_pointer);status=pointer['status'];gate=data/pointer['attempt_relative']
        need(status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed'
            and status['validity']=='valid'and status['process_evidence']['runtime_provenance']=='loaded_files_captured'
            and status['process_evidence']['cooperative_capture']=='completed','successful_closed_recovery_native')
        runtime=read(gate/'runtime.json');need(source_closure(source)==runtime['source_closure'],'unchanged_recovery_source')
        protocol=read(gate/'source-protocol.json');need(protocol['kind']=='axone_main_physical_recovery_contract'
            and protocol['expected_test_ids']==[r.PREFIX+i for i in r.IDS],'exact_recovery_native_protocol')
        if 'auxiliary_gate_producer' in protocol:
            auxiliary=protocol['auxiliary_gate_producer'];actual=read(gate/'producer.json')
            need(actual['sha256']==auxiliary['sha256']and actual['size']==auxiliary['bytes'],
                'recovery_auxiliary_producer_identity')
            import subprocess
            original_bytes=subprocess.check_output(['git','-C',str(source),'show',auxiliary['root_commit']+':'+auxiliary['workspace_path']],
                creationflags=0x08000000)
            need(len(original_bytes)==auxiliary['bytes']and sha(original_bytes)==auxiliary['sha256'],
                'recovery_auxiliary_published_source')
        for record in protocol['source_records']:
            need(r.source_record(source,record['workspace_path'])==record,'recovery_declared_source_changed')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==10 and {t.get('classname')+'.'+t.get('name')for t in tests}==set(protocol['expected_test_ids'])
            and all(t.get('status')=='run'and t.get('result')=='completed'and not list(t.iter('failure'))and not list(t.iter('skipped'))for t in tests),
            'ten_actual_successful_recovery_cases')
        process=read(gate/'native-gate/process/result.json');need(process['all_processes_closed'] is True
            and process['descendants_terminated'] is False and process['execution']=='completed'and process['returncode']==0,'recovery_native_natural_closure')
        parent_pointer,original=r.parents(source,data)
        rows=r.input_rows(data,[r.condition(source,data,parent_pointer,row)for row in original['cases']])
        for i,declaration in enumerate(protocol['external_data_inputs']):
            verify_bundle(Path(declaration['path']),expected_rows=rows[i*32:(i+1)*32])
        need(read(gate/'physical-recovery-inputs-after.json')['all_original_inputs_rechecked'] is True,'recovery_post_native_recheck')
        codec=load('physical_archive_codec',source/r.SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        audit=load('physical_archive_audit',source/r.SCRIPTS/'main_training_audit.py')
        original_by_id={v['case_id']:v for v in original['cases']}
        for declaration,selected in zip(protocol['conditions'],r.IDS):
            c=read(source/declaration['workspace_path']);old=original_by_id[selected]
            need(c==r.condition(source,data,parent_pointer,old),'recovery_configuration_parent_binding')
            folder=gate/'native-gate/native/AxoneMainPhysicalRecovery'/selected;study=read(folder/'study.json')
            need(study['kind']=='axone_main_physical_recovery_observation'and study['id']==selected and study['complete'] is True
                and all(study[k] is True for k in ('initial_full_model_equal','observed_final_physics_equal','cold_graph_readback_equal'))
                and all(study[k] is False for k in ('training_executed','calibration_executed','classification_evaluated','dynamic_checkpoint','training_attestation_transferred'))
                and study['source_dataset_origin']=='fresh_declared_initial_target'
                and study['original_training_state']==old['training_state'] and study['original_presentations']==old['saved_windows'],
                'recovery_native_scope_or_outcome_changed')
            records={v['path']:v for v in study['artifacts']}
            need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},'recovery_artifact_inventory')
            for record in records.values():codec.payload(folder,record)
            def payload(name):
                matches=[n for n in (name,name+'.zlib')if n in records];need(len(matches)==1,'recovery_missing_payload:'+name)
                return codec.payload(folder,records[matches[0]])
            def original_payload(record):
                b=Path(record['path']).read_bytes();need(len(b)==record['bytes']and sha(b)==record['sha256'],'recovery_original_payload_changed')
                if record.get('encoding')=='qt-qcompress-zlib-v1':
                    import zlib
                    b=zlib.decompress(b[4:]);need(len(b)==record['raw_bytes']and sha(b)==record['raw_sha256'],'recovery_original_raw_hash')
                return b
            initial=json.loads(payload('initial-model.json'));need(initial==json.loads(original_payload(c['original_initial_model'])),'recovery_initial_model_changed')
            audit_identity(initial)
            training_raw=original_payload(c['original_training_report']);need(sha(training_raw)==old['training_report_raw_sha256']
                and json.loads(payload('original-training.json'))==json.loads(training_raw),'recovery_training_report_changed')
            need(json.loads(payload('recovery-configuration.json'))==c,'recovery_actual_config_changed')
            observed=read(c['observed_identities']['path']);config=read(source/c['original_configuration']['workspace_path'])
            condition=read(source/config['source_condition_record']['workspace_path']);corpus=read(source/config['corpus_record']['workspace_path'])
            domain=audit.main_domain(config,condition,corpus);archive=json.loads(payload('reconstructed-archive.json'))
            checked=audit.audit_archive(archive,training_raw,observed,domain,canonical)
            need(archive['sha256']==study['archive_sha256']and archive['lineage']['source_input_fingerprint_sha256']==old['source_input_fingerprint_sha256']
                and archive['lineage']['source_archive_manifest_sha256']==parent_pointer['manifest']['sha256']
                and 'training_exact'not in archive['lineage'],'recovery_external_lineage')
            result['cases'].append(dict(case_id=selected,original_training_state=old['training_state'],original_presentations=old['saved_windows'],
                original_native_manifest_sha256=old['native_manifest_sha256'],original_train_root=r.PARENT,
                reconstructed_archive=checked,artifact=records['reconstructed-archive.json.zlib'],
                reconstruction_native_manifest_sha256=pointer['manifest']['sha256'],new_training=False))
        need(source_closure(source)==runtime['source_closure'],'recovery_source_changed_during_audit')
        result.update(analysis_complete=True,native_pointer=str(a.gate_pointer),native_manifest_sha256=pointer['manifest']['sha256'],
            root_commit=runtime['source_closure']['root']['head'],parent_readback_manifest_sha256=parent_pointer['manifest']['sha256'],
            recovered_cases=10,original_exact_cases=6,original_invalid_observation_cases=4,
            scope='All ten new physical archives and original audited outcomes; no Train, classification or dynamic checkpoint. Native cold import is not an independent numerical replay.')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes((json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','recovered_cases','error')}));return 0 if result['analysis_complete']else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','gate-pointer','output'):p.add_argument('--'+n,type=Path,required=True)
    raise SystemExit(analyze(p.parse_args()))
