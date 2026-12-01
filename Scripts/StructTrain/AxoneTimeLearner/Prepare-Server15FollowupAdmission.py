"""Refresh two declaration-only protocols from committed sources on .15."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/30-followup-admission'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'
PAIRS=(('P4-main-dendritic-training-admission-v1','P4-main-dendritic-training-admission-v2',
        'dendritic_main_training_admission_contract','P4DendriticPlan.'),
       ('P6-main-axone-evaluation-admission-v3','P6-main-axone-evaluation-admission-v4',
        'axone_main_evaluation_admission_v3_contract','P6MainPlan.'))
OWN=('Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15FollowupAdmission.py',
     'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15FollowupAdmission.ps1',
     'Docs/StructTrain/AxoneTimeLearner/FollowupAdmissionProtocol.ru.md')


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
                     input=payload,capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
    return p.stdout


def encoded(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def refreshed(recipe,old,new,records,commit):
    value=dict(recipe,protocol_id=new,previous_admission_protocol_id=old,
               preparation_source_commit=commit,scientific_result=None,models_executed=False)
    value['source_records']=[records[n] for n in sorted({r['workspace_path'] for r in recipe['source_records']}|set(OWN))]
    return encoded(value)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060'
    assert len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    state={'kind':'main_followup_admission_preparation','schema_version':1,'complete':False,
           'models_executed':False,'native_build_started':False,'source_root_commit':a.root_commit,
           'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        originals=[json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+BASE[4:]+old+'.json'))
                   for old,_,_,_ in PAIRS]
        names=set(OWN)
        for recipe in originals:names.update(r['workspace_path'] for r in recipe['source_records'])
        groups={}
        for name in sorted(names):
            repo,head,relative=ROOT,a.root_commit,name
            for prefix,commit in modules.items():
                if name.startswith(prefix+'/'):repo,head,relative=ROOT/prefix,commit,name[len(prefix)+1:];break
            groups.setdefault((repo,head),[]).append((name,relative))
        records={}
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in rows).encode());offset=0
            for name,_ in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split()
                assert len(header)==3 and header[1]==b'blob';size=int(header[2])
                content=raw[end+1:end+1+size];offset=end+size+2
                assert len(content)==size and raw[offset-1:offset]==b'\n'
                if name.endswith('.py'):ast.parse(content,filename=name)
                content=content.replace(b'\r\n',b'\n')
                records[name]={'workspace_path':name,'canonical_lf_bytes':len(content),
                               'canonical_lf_sha256':hashlib.sha256(content).hexdigest()}
            assert offset==len(raw)
        generated=out/'generated';generated.mkdir();files=[];summaries=[]
        for recipe,(old,new,kind,prefix) in zip(originals,PAIRS):
            assert recipe['kind']==kind and recipe['runtime_execution_allowed'] is True
            ids=recipe['expected_test_ids'];assert len(ids)==len(set(ids))==9 and all(s.startswith(prefix) for s in ids)
            assert recipe['model_calculate_called_by_tests'] is False
            raw=refreshed(recipe,old,new,records,a.root_commit)
            assert len(raw)<=1024**2 and refreshed(json.loads(encoded(recipe)),old,new,records,a.root_commit)==raw
            value=json.loads(raw)
            name=BASE+new+'.json';path=generated/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            files.append(name);summaries.append({'protocol_id':new,'kind':kind,'cases':9,'bytes':len(raw),
                'sha256':hashlib.sha256(raw).hexdigest(),'source_record_count':len(value['source_records']),
                'expected_test_ids':ids,'replay_bytewise_equal':True})
        bundle=out/'main-followup-admission-v1.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:
            for name in files:z.write(generated/name,name)
        state.update(complete=True,source_modules=modules,protocols=summaries,files=files,
                     bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()},
                     native_execution_verified=False,scientific_result=None)
    except Exception as error:
        state['error']=str(error);state['traceback']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(state))
    compact={k:v for k,v in state.items() if k not in ('traceback','protocols','files')}
    compact['protocols']=[{k:v for k,v in r.items() if k!='expected_test_ids'} for r in state.get('protocols',[])]
    (out/'compact-result.json').write_bytes(encoded(compact))
    print(json.dumps(compact,ensure_ascii=False))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
