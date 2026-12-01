"""Publish immutable engineering contracts for actual feedback observer changes."""
from __future__ import annotations
import argparse
import ast
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/39-local-feedback-observer'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PAIRS=[('P5-local-training-v2','P5-local-feedback-observer-v1'),
       ('P5-local-m4-training-v7','P5-local-m4-observer-control-v1'),
       ('P5-local-m4-initialization-v3','P5-local-m4-initialization-v4'),
       ('P4-main-axone-admission-v4','P4-main-axone-admission-v5'),
       ('P6-main-axone-evaluation-admission-v7','P6-main-axone-evaluation-admission-v8')]
NEW_NAMES=['FullReferenceTeacherIdentityTrace','RevisionObserverTeacherIdentityTrace',
           'FullReferenceActivityIdentityTrace','RevisionObserverActivityIdentityTrace',
           'ChangedTeacherDatasetDelayIsRejectedByRevisionObservers','ChangedTeacherPulseWidthIsRejectedByRevisionObservers',
           'ReboundFeedbackInputIsRejectedByRevisionObservers','NormalizedTeacherFrequencyStillRequiresActualOneShotState']
OWN=[SCRIPTS+n for n in ('Prepare-Server15FeedbackObserver.py','Validate-Server15FeedbackObserver.ps1',
     'Analyze-Server15LocalFeedbackM4Control.py','Analyze-Server15LocalTraining.py','Analyze-Server15ColdFeedback.py',
     'Run-Server15NativeGate.py','Seal-Server15Attempt.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/LocalFeedbackObserverProtocol.ru.md']
OWN += ['Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+name for name in
        ('AxoneLocalTraining.cpp','AxoneLocalTraining.h','ModelIdentity.cpp','ModelIdentity.h')]

def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
             GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,env=env)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-3000:])
    return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060'
    assert len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    state={'kind':'axone_feedback_observer_source_preparation','schema_version':1,'complete':False,
           'models_executed':False,'native_build_started':False,'root_commit':a.root_commit,
           'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        recipes=[json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+BASE[4:]+old+'.json')) for old,new in PAIRS]
        names=set(OWN)
        for recipe in recipes:names.update(r['workspace_path'] for r in recipe['source_records'])
        groups={}
        for name in sorted(names):
            repo,head,relative=ROOT,a.root_commit,name
            for prefix,h in modules.items():
                if name.startswith(prefix+'/'):repo,head,relative=ROOT/prefix,h,name[len(prefix)+1:];break
            groups.setdefault((repo,head),[]).append((name,relative))
        records={};parsed={'python':0,'powershell':0}
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();assert len(header)==3 and header[1]==b'blob'
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2;assert len(content)==size and raw[offset-1:offset]==b'\n'
                if name.endswith('.py'):ast.parse(content,filename=name);parsed['python']+=1
                if name.endswith('.ps1'):
                    path=out/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
                    script="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
                    check=subprocess.run(['powershell.exe','-NoProfile','-EncodedCommand',base64.b64encode(script.encode('utf-16le')).decode()],capture_output=True,text=True)
                    assert check.returncode==0,check.stdout+check.stderr;parsed['powershell']+=1
                canonical=content.replace(b'\r\n',b'\n')
                records[name]={'workspace_path':name,'canonical_lf_bytes':len(canonical),'canonical_lf_sha256':hashlib.sha256(canonical).hexdigest()}
            assert offset==len(raw)
        summaries=[];files=[];generated=out/'generated'
        for recipe,(old,new) in zip(recipes,PAIRS):
            value=copy.deepcopy(recipe);value.update(protocol_id=new,previous_protocol_id=old,preparation_source_commit=a.root_commit,
                models_executed=False,scientific_result=None,source_records=[records[n] for n in sorted(records)])
            if new=='P5-local-feedback-observer-v1':
                value['kind']='axone_local_feedback_observer_contract'
                value['expected_test_ids'] += ['AxoneLocalPhysicalCheck.'+name for name in NEW_NAMES]
                original=copy.deepcopy(value['cases'][0])
                for i,name in enumerate(NEW_NAMES):
                    case=copy.deepcopy(original);case['id']='AxoneLocalPhysicalCheck.'+name
                    case['feedback_revision_observers']=not name.startswith('FullReference')
                    if i<4:
                        case.update(learning_presentations=2,maximum_presentations=6,
                            feedback_mode='receiver_activity' if 'Activity' in name else 'physical_teacher')
                    else:case['scope']='Intentional invalid observation or authority boundary'
                    value['cases'].append(case)
                assert len(value['expected_test_ids'])==61 and len(value['cases'])==16
                value['observer_equivalence']={'every_sample_checked':True,'forced_full_boundary_checks':True,
                    'required_bytewise_equal_pairs':2,'windows_per_mode_per_pair':6,'samples_per_window':601}
            elif new=='P5-local-m4-observer-control-v1':
                value['kind']='axone_local_m4_observer_control_contract'
                value['expected_test_ids']=[s for s in value['expected_test_ids'] if s.endswith('/aligned_teacher_frozen')]
                assert len(value['expected_test_ids'])==1
                value.update(maximum_wall_seconds=3600,scope='Changed-program regression: all nine windows must equal the accepted 076e0260 control.',
                             baseline_native_attempt='local-m4-smoke-076e0260-01',classification_evaluated=False,all_spans_covered=False)
            canonical=encoded(value);assert len(canonical)<=1024**2 and canonical==encoded(json.loads(canonical))
            name=BASE+new+'.json';path=generated/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(canonical);files.append(name)
            summaries.append({'protocol_id':new,'cases':len(value['expected_test_ids']),'bytes':len(canonical),
                              'sha256':hashlib.sha256(canonical).hexdigest(),'replay_bytewise_equal':True})
        bundle=out/'feedback-observer-protocols-v1.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:
            for name in files:z.write(generated/name,name)
        state.update(complete=True,source_modules=modules,parsed_sources=parsed,protocols=summaries,unique_source_records=len(records),files=files,
                     bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception as error:state.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_bytes(encoded(state));print(json.dumps({k:v for k,v in state.items() if k not in ('traceback','files')},ensure_ascii=False))
    return 0 if state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
