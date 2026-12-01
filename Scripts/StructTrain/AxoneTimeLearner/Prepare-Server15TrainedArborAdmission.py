"""Verify published P8 source contracts and stage the exact admission controller."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/60-trained-arbor-admission'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
STAGE={
    'Validate-Server15TrainedArborAdmission.ps1':'Validate-Server15TrainedArborAdmission-v1.ps1',
    'Launch-Server15TrainedArborAdmission.ps1':'Launch-Server15TrainedArborAdmission-v1.ps1',
    'Seal-Server15Attempt.py':'Seal-Server15TrainedArborAdmission-v1.py'}
def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    sys.dont_write_bytecode=True;need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'admission_server_and_commit')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_admission_preparation_required');out.mkdir()
    result={'kind':'axone_trained_arbor_admission_preparation','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'producer_sha256':sha(Path(__file__).read_bytes()),'models_executed':False,
        'native_build_started':False,'native_controller_started':False,'checks':[]}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        result['module_commits']=modules
        def location(name):
            need(not name.startswith('/') and '..' not in name.split('/') and '\\' not in name,'admission_source_path')
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def blob(name):
            repo,head,relative=location(name);return git(repo,'show',head+':'+relative)
        records={};protocols=[]
        for name,count,model in (('P8-trained-arbor-transfer-admission-v1',5,False),('P8-single-receiver-arbor-binding-v1',8,True)):
            recipe=json.loads(blob(BASE+'protocols/'+name+'.json'))
            need(recipe['protocol_id']==name and recipe['runtime_execution_allowed'] is True and
                len(recipe['expected_test_ids'])==len(set(recipe['expected_test_ids']))==count and
                recipe['model_calculate_called_by_tests'] is model and recipe['trained_M4_transfer_executed'] is False,'admission_protocol_scope')
            protocols.append({'protocol_id':name,'expected_test_ids':recipe['expected_test_ids'],'model_calculate_called_by_tests':model})
            for r in recipe['source_records']:
                n=r['workspace_path'];need(n not in records or records[n]==r,'admission_conflicting_source_records');records[n]=r
        required={'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborArchive.h',
            'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp','Tests/Integration/Support/AxoneArborTransferPlan.h',
            'Tests/Integration/Support/AxoneTrainedArborTransfer.inc'}
        need(required<=set(records),'admission_component_or_decoder_missing')
        need(len([n for n in records if n.startswith(BASE+'P8/trained-arbor-transfer-source-v1/span')])==50,'admission_fifty_source_cases_missing')
        groups={}
        for n in sorted(records):
            repo,head,relative=location(n);groups.setdefault((repo,head),[]).append((n,relative))
        for (repo,head),entries in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in entries).encode());offset=0
            for n,relative in entries:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','admission_declared_blob_missing:'+n)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','admission_truncated_blob')
                canonical=payload.replace(b'\r\n',b'\n');r=records[n]
                need(len(canonical)==r['canonical_lf_bytes'] and sha(canonical)==r['canonical_lf_sha256'],'admission_published_source_changed:'+n)
            need(offset==len(raw),'admission_unconsumed_git_output')
        result['checks'].append({'id':'all_published_source_records_match_final_root_and_gitlinks','passed':True,'records':len(records)})
        need(sha((CONTROL/'Initialize-Server15-managed-v3.ps1').read_bytes())=='d2f3065bea185b28dc1a42bf6bbc4b46dd28e18e414dc5a691719cd8069dbd26','admission_initializer_changed')
        staging=out/'staged';staging.mkdir();staged=[]
        for original,target in STAGE.items():
            raw=blob(SCRIPTS+original);path=staging/target;path.write_bytes(raw)
            if original.endswith('.ps1'):
                command="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
                check=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True)
                need(check.returncode==0,'admission_PowerShell_parse_failed:'+check.stdout.decode(errors='replace'))
            else:ast.parse(raw,filename=original)
            need(not (CONTROL/target).exists(),'admission_staging_target_already_exists:'+target)
            staged.append({'workspace_path':SCRIPTS+original,'path':str(CONTROL/target),'bytes':len(raw),'sha256':sha(raw)})
        for r in staged:
            raw=(staging/Path(r['path']).name).read_bytes()
            with Path(r['path']).open('xb') as f:f.write(raw)
            need(sha(Path(r['path']).read_bytes())==r['sha256'],'admission_published_controller_changed')
        result['staged_files']=staged;result['protocols']=protocols
        result['checks'].append({'id':'two_PowerShell_parses_and_exact_committed_producer_staging','passed':True})
        result['analysis_complete']=True
    except BaseException as error:result['error']=str(error);result['traceback']=traceback.format_exc()
    (out/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ('analysis_complete','root_commit','native_controller_started')}|{'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
