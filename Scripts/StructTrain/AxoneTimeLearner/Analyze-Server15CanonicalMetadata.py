"""Verify the compiled threshold-boundary recorder against three original closed payloads."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256 and sha(args.gate_helper.read_bytes())==args.gate_helper_sha256,
        'metadata_replay_dependency_changed')
    adapter=module(args.archive_adapter,'metadata_archive');helper=module(args.gate_helper,'metadata_gate')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_metadata_audit_required');output.mkdir(parents=True)
    result={'kind':'axone_canonical_metadata_replay_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,1,adapter,args)
        require(contract['kind']=='axone_canonical_metadata_contract' and contract['protocol_id']=='P4-P6-canonical-metadata-replay-v1',
            'metadata_replay_protocol_changed')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source)==runtime['source_closure'],'metadata_replay_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'metadata_replay_source_record_changed')
        payload=module(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','metadata_payload').payload
        config=read(source/contract['condition_workspace_path']);original_pointer=data/config['native_pointer_relative']
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=original_pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        original=read(original_pointer);require(original['manifest']['sha256']==config['native_manifest_sha256'] and
            original['status']['native_checks_passed'] is True,'metadata_original_native_changed')
        original_folder=data/config['study_relative'];original_raw=(original_folder/'study.json').read_bytes();study=read(original_folder/'study.json')
        original_record=next(r for r in study['index'] if r['id']=='cal16')
        folder=gate/'native-gate/native/AxoneCanonicalMetadataReplay/cal16';report=read(folder/'study.json');record=report['replayed_index']
        require(report['kind']=='axone_canonical_metadata_replay' and report['schema_version']==1 and report['complete'] is True and
            report['native_model_executed'] is False and report['input_native_manifest_sha256']==original['manifest']['sha256'] and
            report['input_study_sha256']==sha(original_raw) and report['original_index']==original_record and
            report['sampling_threshold']==record['threshold']==1. and report['live_threshold_after_close']==original_record['threshold']!=1. and
            report['all_three_primary_payloads_preserved'] is True,'metadata_replay_boundary_not_reproduced')
        declared={r['path']:r for r in report['artifacts']}
        require(len(declared)==3 and {p.name for p in folder.iterdir()}=={'study.json',*declared},'metadata_replay_inventory_changed')
        checked=[]
        for key in ('trace','observation','physical'):
            require(declared[record[key]['path']]==record[key],'metadata_replay_undeclared_payload')
            before=payload(original_folder,original_record[key]);after=payload(folder,record[key]);require(before==after,'metadata_replay_modified_primary_payload')
            checked.append({'kind':key,'bytes':len(before),'raw_sha256':sha(before)})
        lhs={k:v for k,v in original_record.items() if k not in ('threshold','trace','observation','physical')}
        rhs={k:v for k,v in record.items() if k not in ('threshold','trace','observation','physical')}
        require(lhs==rhs and source_closure(source)==runtime['source_closure'],'metadata_replay_modified_other_labels_or_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],original_native_manifest_sha256=original['manifest']['sha256'],
            native_control_cases=1,native_model_executed=False,primary_payloads_checked=checked,observed_threshold=1.,
            old_post_finish_threshold=original_record['threshold'],scope='Compiled recorder replay of existing cal16 payloads; no neural dynamics, new training or classifier evaluation.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'error':result.get('error')}));return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
