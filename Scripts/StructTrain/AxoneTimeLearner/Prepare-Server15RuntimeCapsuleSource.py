"""Freeze capsule/recovery producers and check them on .15 without running a model."""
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
BRANCH='work/axone_timelearner/89-runtime-execution-capsule';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
FILES=[SCRIPTS+n for n in ('runtime_execution_capsule.py','test_runtime_execution_capsule.py',
    'Prepare-Server15RuntimeCapsuleSource.py','Resume-Server15TenWorkerControl.ps1','Launch-Server15TenWorkerRecovery.ps1')]
FILES+=['Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/runtime-capsule-v1.json',
    'Docs/StructTrain/AxoneTimeLearner/RuntimeExecutionCapsuleProtocol.ru.md']


def need(v,r):
    if not v:raise RuntimeError(r)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):
    q=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2000:]);return q.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_capsule_qualification_required');out.mkdir()
    v=dict(kind='axone_runtime_capsule_source_qualification',schema_version=1,root_commit=a.root_commit,analysis_complete=False,
        producer_sha256=sha(Path(__file__).read_bytes()),unit_tests=0,models_executed=False,cpp_compiled=False,production_runtime_created=False)
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        bin_head=git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
        git(ROOT/'Bin','fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        source=out/'source';source.mkdir();records=[]
        for name in FILES:
            repo,head,path=(ROOT/'Bin',bin_head,name[4:]) if name.startswith('Bin/') else (ROOT,a.root_commit,name)
            raw=git(repo,'show',head+':'+path);target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            if name.endswith('.py'):ast.parse(raw,filename=name)
            records.append(dict(workspace_path=name,bytes=len(raw),sha256=sha(raw)))
        need((source/SCRIPTS/'Prepare-Server15RuntimeCapsuleSource.py').read_bytes()==Path(__file__).read_bytes(),'capsule_unregistered_preparer')
        scratch=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Temporary')/out.name;scratch.mkdir(parents=True)
        env=dict(os.environ,TEMP=str(scratch),TMP=str(scratch),GIT_OPTIONAL_LOCKS='0')
        q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'test_runtime_execution_capsule.py')],capture_output=True,env=env,timeout=120)
        (out/'tests.stdout.log').write_bytes(q.stdout);(out/'tests.stderr.log').write_bytes(q.stderr)
        need(q.returncode==0 and b'Ran 17 tests' in q.stderr and b'skipped=' not in q.stderr,'capsule_tests_failed:'+q.stderr.decode(errors='replace')[-3000:])
        parsed=[]
        for name in ('Resume-Server15TenWorkerControl.ps1','Launch-Server15TenWorkerRecovery.ps1'):
            script=source/SCRIPTS/name
            command="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(script)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String;exit 1}"
            q=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,timeout=30)
            need(q.returncode==0,'capsule_powershell_syntax:'+q.stderr.decode(errors='replace')[-1000:]);parsed.append(name)
        need(all((source/r['workspace_path']).stat().st_size==r['bytes'] and sha((source/r['workspace_path']).read_bytes())==r['sha256'] for r in records),'capsule_qualification_source_changed')
        v.update(analysis_complete=True,unit_tests=17,parsed_python=3,powershell_parsed=parsed,source_records=records,
            scientific_root_for_recovery='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1')
    except Exception:v['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v.get(k) for k in ('analysis_complete','unit_tests','powershell_parsed','error')}))
    return 0 if v['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
