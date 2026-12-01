"""Compare every physical sample of the changed M4 control with accepted data."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','baseline-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    need(sha(a.archive_adapter)==a.archive_adapter_sha256,'control_adapter_changed');adapter=load(a.archive_adapter,'m4_regression_archive')
    data,_,_=adapter.root_identity(a.data_root,a.archive_id);out=a.output.resolve()
    need(out.is_relative_to(data/'Experiments') and not out.exists(),'fresh_m4_regression_analysis_required');out.mkdir(parents=True)
    result={'kind':'axone_local_feedback_m4_control_analysis','schema_version':1,'analysis_complete':False,
            'model_executed':False,'scientific_training_result':None,'full_P5_accepted':False,
            'classification_evaluated':False,'producer_sha256':sha(Path(__file__))}
    try:
        roots=[];pointers=[];runtimes=[]
        expected_id='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
        for current,path in ((True,a.gate_pointer),(False,a.baseline_pointer)):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=a.archive_id,verify_pointer=path,maximum_bytes=8*1024**3,maximum_files=20000))
            ptr=read(path);status=ptr['status'];e=status['process_evidence']
            need(status['role']=='native' and status['validity']=='valid' and status['native_checks_passed'] is True and
                 status['process_closure']=='bound_windows_job_closed' and e['runtime_provenance']=='loaded_files_captured' and
                 e['cooperative_capture']=='completed','m4_regression_requires_closed_captured_native')
            gate=data/ptr['attempt_relative'];verdict=read(gate/'result.json');protocol=read(gate/'source-protocol.json');rt=read(gate/'runtime.json')
            need(verdict['native_checks_passed'] is True and verdict['expected_cases']==1,'m4_regression_single_actual_case_required')
            cases=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
            need(len(cases)==1 and cases[0].get('classname')+'.'+cases[0].get('name')==expected_id and
                 cases[0].get('status')=='run' and cases[0].get('result')=='completed' and
                 not list(cases[0].iter('failure')) and not list(cases[0].iter('skipped')),'m4_regression_xml_changed')
            if current:
                need(protocol['kind']=='axone_local_m4_observer_control_contract' and
                     protocol['protocol_id'] in ('P5-local-m4-observer-control-v1','P5-local-m4-observer-control-v2',
                                                'P5-local-m4-observer-control-v3') and protocol['expected_test_ids']==[expected_id],
                     'm4_regression_current_protocol_changed')
            else:
                need(ptr['attempt_relative']=='NativeChecks/local-m4-smoke-076e0260-01' and
                     ptr['manifest']['sha256']=='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9' and
                     verdict['selected_test_id']==expected_id and protocol['protocol_id']=='P5-local-m4-training-v7',
                     'm4_regression_baseline_changed')
            roots.append(gate/'native-gate/native/AxoneLocalM4/aligned_teacher_frozen');pointers.append(ptr);runtimes.append(rt)
        source=Path(runtimes[0]['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        need(source_closure(source)==runtimes[0]['source_closure'],'m4_regression_sdk_changed')
        codec=load(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','m4_control_codec')
        studies=[];payloads=[]
        for folder in roots:
            study=read(folder/'study.json');studies.append(study)
            need(study['complete'] is True and study['training_complete'] is True and study['training_state']=='Exact' and
                 study['training_presentations']==len(study['index'])==9 and study['final_delay_ticks']==[540,455,293,40] and
                 study['classification_evaluated'] is False and study['training_attestation_transferred'] is False,'m4_regression_outcome_changed')
            records={r['path']:r for r in study['artifacts']}
            need(len(records)==len(study['artifacts']) and {f.name for f in folder.iterdir()}=={'study.json',*records},'m4_regression_inventory_changed')
            values={name:codec.payload(folder,record) for name,record in records.items()};payloads.append(values)
        rows=[]
        for i,(left,right) in enumerate(zip(studies[0]['index'],studies[1]['index'])):
            need(left['id']==right['id']=='train'+str(i) and left['phase']==right['phase']=='Train','m4_regression_window_order_changed')
            row={'id':'train'+str(i)}
            for key in ('trace','feedback_trace'):
                a_raw=payloads[0][left[key]['path']];b_raw=payloads[1][right[key]['path']]
                need(a_raw==b_raw and len(a_raw.splitlines())==30002,'m4_regression_changed_physical_samples')
                row[key]={'bytes':len(a_raw),'sha256':hashlib.sha256(a_raw).hexdigest(),'rows':30001,'bytewise_equal':True}
            rows.append(row)
        need(payloads[0]['condition.json']==payloads[1]['condition.json'],'m4_regression_changed_source_condition')
        report=json.loads(payloads[0]['training.json.zlib']);checks=report['feedback_identity_checks']
        need(checks['mode']=='revision_observers' and checks['every_sample_checked'] is True and
             checks['forced_full_boundary_checks'] is True and int(checks['route_cache_hits'])>9*30001,
             'm4_regression_observer_not_exercised')
        need(source_closure(source)==runtimes[0]['source_closure'],'m4_regression_analysis_changed_sdk')
        result.update(analysis_complete=True,windows=9,samples_per_window=30001,trace_pairs=rows,
                      final_delay_ticks=[540,455,293,40],fresh_training_state='Exact',feedback_identity_checks=checks,
                      native_manifest_sha256=pointers[0]['manifest']['sha256'],baseline_manifest_sha256=pointers[1]['manifest']['sha256'],
                      source_commit=runtimes[0]['source_closure']['root']['head'])
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','windows','source_commit','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
