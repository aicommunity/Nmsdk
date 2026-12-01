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
BRANCH='work/axone_timelearner/90-main-matrix-runtime-recovery';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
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
    p.add_argument('--local-p6',action='store_true');a=p.parse_args();sys.dont_write_bytecode=True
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
        names=list(FILES)
        if a.local_p6:names += [SCRIPTS+'Resume-Server15LocalEvaluationGroups.ps1',SCRIPTS+'Launch-Server15LocalEvaluationRecovery.ps1',
            'Docs/StructTrain/AxoneTimeLearner/LocalEvaluationRuntimeRecoveryProtocol.ru.md',
            'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-all-spans-local-m4-evaluation-admission-v2-039cc70e-v1.json']
        for name in names:
            repo,head,path=(ROOT/'Bin',bin_head,name[4:]) if name.startswith('Bin/') else (ROOT,a.root_commit,name)
            raw=git(repo,'show',head+':'+path);target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            if name.endswith('.py'):ast.parse(raw,filename=name)
            records.append(dict(workspace_path=name,bytes=len(raw),sha256=sha(raw)))
        need((source/SCRIPTS/'Prepare-Server15RuntimeCapsuleSource.py').read_bytes()==Path(__file__).read_bytes(),'capsule_unregistered_preparer')
        scratch=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Temporary')/out.name;scratch.mkdir(parents=True)
        env=dict(os.environ,TEMP=str(scratch),TMP=str(scratch),GIT_OPTIONAL_LOCKS='0')
        if a.local_p6:
            prior_root='4abe34bc3fc22b230c33241d13ac98ff2c1a93a7'
            prior=CONTROL/'runtime-capsule-source-01';old=json.loads((prior/'result.json').read_bytes())
            need(old['analysis_complete'] is True and old['unit_tests']==17 and old['root_commit']==prior_root,'capsule_prior_tests_not_qualified')
            log=(prior/'tests.stderr.log').read_bytes()
            need(b'Ran 17 tests' in log and b'OK' in log and b'skipped=' not in log,'capsule_prior_tests_incomplete')
            old_bin=git(ROOT,'ls-tree',prior_root,'Bin').decode().split()[2]
            for name in (SCRIPTS+'runtime_execution_capsule.py',SCRIPTS+'test_runtime_execution_capsule.py',FILES[-2]):
                repo,head,path=(ROOT/'Bin',old_bin,name[4:]) if name.startswith('Bin/') else (ROOT,prior_root,name)
                need((source/name).read_bytes()==git(repo,'show',head+':'+path),'capsule_previously_tested_code_changed')
            v.update(unit_tests_executed_now=0,reused_unit_test_count=17,prior_qualification_sha256=sha((prior/'result.json').read_bytes()))
            scientific='17867dbdc49305041e8538c5a71d23c0839ae37b'
            memory_check=CONTROL/'local-memory-wait-source-01/result.json'
            memory=json.loads(memory_check.read_bytes())
            need(memory['analysis_complete'] is True and memory['root_commit']=='a16b2b379b7cb94056fd13ede31e706222ae2290' and memory['tests_executed']==30 and
                 memory['models_executed'] is False,'capsule_p6_memory_admission_not_qualified')
            for record in memory['source_records']:
                raw=git(ROOT,'show',scientific+':'+record['workspace_path'])
                need(len(raw)==record['bytes'] and sha(raw)==record['sha256'],'capsule_p6_tested_memory_admission_changed')
            v.update(local_memory_admission_checked=True,memory_admission_qualification_sha256=sha(memory_check.read_bytes()))
            publication_check=CONTROL/'local-rebinding-publication-source-01/result.json'
            publication=json.loads(publication_check.read_bytes())
            need(publication['analysis_complete'] is True and publication['root_commit']==scientific and
                 publication['tests_executed']==30 and publication['models_executed'] is False,'capsule_p6_rebinding_publication_not_qualified')
            for record in publication['source_records']:
                raw=git(ROOT,'show',scientific+':'+record['workspace_path'])
                need(len(raw)==record['bytes'] and sha(raw)==record['sha256'],'capsule_p6_tested_rebinding_publication_changed')
            v.update(rebinding_publication_checked=True,publication_qualification_sha256=sha(publication_check.read_bytes()))
            pins={n:git(ROOT,'ls-tree',scientific,n).decode().split()[2] for n in ('Libraries/Nmsdk-PulseLib','Rdk')}
            need(pins=={'Libraries/Nmsdk-PulseLib':'c2f18108f8b6633ffda4fb0b1586b557782dfcd5',
                'Rdk':'d65b1e3f2366f49ec998832bdd9b24c4e4a70b35'},'capsule_p6_scientific_profile_changed')
            staged=[]
            for name,path in [('Seal-Server15Attempt.py',CONTROL/'Seal-Server15Attempt-local-p6-group-control-v1.py'),
                ('local_evaluation_group_publication.py',CONTROL/'local_evaluation_group_publication-v2.py')]:
                raw=git(ROOT,'show',scientific+':'+SCRIPTS+name)
                if name=='local_evaluation_group_publication.py' and not path.exists():
                    with path.open('xb')as stream:stream.write(raw)
                need(path.read_bytes()==raw,'capsule_p6_staged_original_helper_changed')
                staged.append(dict(path=str(path),sha256=sha(raw)))
            v.update(local_p6_recovery_scripts_checked=True,p6_scientific_root=scientific,p6_scientific_modules=pins,original_p6_staged_helpers=staged)
            sdk=Path(r'C:\Projects\nmsdk-axone-sdks\039cc70e')
            original=json.loads((sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-all-spans-local-m4-evaluation-admission-v2.json').read_bytes())
            refreshed=json.loads((source/names[-1]).read_bytes())
            need({k:v for k,v in original.items() if k!='source_records'}=={k:v for k,v in refreshed.items() if k!='source_records'},'capsule_decoder_protocol_semantics_changed')
            for record in refreshed['source_records']:
                raw=(sdk/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
                need(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'capsule_decoder_protocol_source_changed')
            data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');decoder=data/'NativeChecks/p6-shared-decoder-full-039cc70e-02'
            gate=json.loads((decoder/'result.json').read_bytes());native_recipe=json.loads((decoder/'source-protocol.json').read_bytes())
            need(native_recipe==refreshed and gate['complete'] is True and gate['native_checks_passed'] is True and
                gate['expected_cases']==5 and gate['selected_test_id'] is None and gate['source_commit']=='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1',
                'capsule_actual_refreshed_decoder_not_accepted')
            q=subprocess.run([sys.executable,'-I','-S','-B',str(sdk/SCRIPTS/'Seal-Server15Attempt.py'),'--data-root',str(data),
                '--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154','--verify-pointer',
                str(data/'Seals/p6-shared-decoder-full-039cc70e-02/pointer.archive.json')],capture_output=True,timeout=60)
            need(q.returncode==0,'capsule_actual_decoder_archive_changed')
            v.update(existing_shared_decoder_admission_checked=True,refreshed_decoder_protocol_sha256=sha((source/names[-1]).read_bytes()))
        else:
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'test_runtime_execution_capsule.py')],capture_output=True,env=env,timeout=120)
            (out/'tests.stdout.log').write_bytes(q.stdout);(out/'tests.stderr.log').write_bytes(q.stderr)
            need(q.returncode==0 and b'Ran 17 tests' in q.stderr and b'skipped=' not in q.stderr,'capsule_tests_failed:'+q.stderr.decode(errors='replace')[-3000:])
            v['unit_tests_executed_now']=17
        parsed=[]
        scripts=['Resume-Server15TenWorkerControl.ps1','Launch-Server15TenWorkerRecovery.ps1']
        if a.local_p6:scripts+=['Resume-Server15LocalEvaluationGroups.ps1','Launch-Server15LocalEvaluationRecovery.ps1']
        for name in scripts:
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
