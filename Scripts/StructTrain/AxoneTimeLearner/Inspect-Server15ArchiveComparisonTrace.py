"""Summarize preserved comparison diagnostics; execute no physical model."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import xml.etree.ElementTree as ET

def require(value,reason):
    if not value:raise RuntimeError(reason)

def short(value):
    text=json.dumps(value,ensure_ascii=False)
    return text if len(text)<=400 else text[:400]+'...'

def difference(first,second,path='$'):
    if type(first)!=type(second):return [{'path':path,'first':short(first),'second':short(second)}]
    if isinstance(first,dict):
        result=[]
        for key in sorted(set(first)|set(second)):
            if key not in first or key not in second:result.append({'path':path+'.'+key,'missing':'first' if key not in first else 'second'})
            else:result.extend(difference(first[key],second[key],path+'.'+key))
        return result
    if isinstance(first,list):
        result=[]
        if len(first)!=len(second):result.append({'path':path+'.length','first':len(first),'second':len(second)})
        for i,(a,b) in enumerate(zip(first,second)):result.extend(difference(a,b,path+f'[{i}]'))
        return result
    if first==second:return []
    result=[{'path':path,'first':short(first),'second':short(second)}]
    if path.endswith('.native_xml') and isinstance(first,str) and isinstance(second,str):
        def node(value):return {'tag':value.tag,'attributes':dict(value.attrib),'text':value.text,'tail':value.tail,'children':[node(v) for v in value]}
        try:result.extend(difference(node(ET.fromstring(first)),node(ET.fromstring(second)),path+'.parsed'))
        except ET.ParseError as error:result.append({'path':path+'.parse_error','error':str(error)})
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--trace',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True);source=args.trace.resolve(strict=True);output=args.output.resolve()
    require(source.is_relative_to(data/'NativeChecks') and output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_external_trace_summary_required')
    attempt=source.parents[2]
    require(source.parent==attempt/'native-gate/process' and source.name in ('stdout.log','stderr.log'),'native_comparison_log_required')
    adapter_path=Path(r'C:\Projects\nmsdk-axone-control\Seal-Server15Attempt-profile-v8.py')
    require(hashlib.sha256(adapter_path.read_bytes()).hexdigest()=='c9142dc754f7f54b7a17b8a631aec5dae7fdc50519d5f322f48c4e144d7952cb','trace_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('trace_archive',adapter_path);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    pointer_path=data/'Seals'/attempt.name/'pointer.archive.json'
    adapter.verify(argparse.Namespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=pointer_path,maximum_bytes=8*1024**3,maximum_files=20000))
    pointer=json.loads(pointer_path.read_bytes());status=pointer['status']
    require(pointer['attempt_relative']==attempt.relative_to(data).as_posix() and status['role']=='native' and
        status['complete'] is True and status['process_closure']=='bound_windows_job_closed','closed_comparison_attempt_required')
    raw=source.read_bytes();blocks=[]
    for line in raw.decode('utf-8').splitlines():
        if line.startswith('ARCHIVE_COMPARISON '):blocks.append({'stage':line.removeprefix('ARCHIVE_COMPARISON '),'documents':[]})
        elif blocks and line.startswith('{'):blocks[-1]['documents'].append(json.loads(line))
    require(blocks,'comparison_trace_not_found');summaries=[]
    for block in blocks:
        documents=block['documents'];summary={'stage':block['stage'],'document_count':len(documents)}
        if len(documents)==2:summary['differences']=difference(*documents)
        summaries.append(summary)
    document={'kind':'axone_archive_comparison_trace_diagnostic','schema_version':1,'analysis_complete':True,'scientific_verdict':None,'model_executed':False,
        'input':str(source),'input_sha256':hashlib.sha256(raw).hexdigest(),'input_manifest_sha256':pointer['manifest']['sha256'],
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'blocks':summaries}
    output.parent.mkdir(parents=True,exist_ok=False)
    with output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(document,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(document,ensure_ascii=False))

if __name__=='__main__':main()
