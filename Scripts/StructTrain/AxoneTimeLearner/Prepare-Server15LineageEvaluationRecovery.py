"""Materialize exact recovery sources, regenerate configs and check on .15 only."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/93-local-evaluation-lineage-recovery'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value:raise RuntimeError(reason)


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),'-c','gc.auto=0','-c','maintenance.auto=false',*args],
        input=payload,capture_output=True,creationflags=0x08000000)
    need(p.returncode==0,'recovery_git:'+p.stderr.decode(errors='replace')[-1000:]);return p.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_recovery_source_output');out.mkdir()
    result=dict(kind='axone_lineage_evaluation_recovery_source_preparation',schema_version=1,
        root_commit=a.root_commit,analysis_complete=False,models_executed=False,new_training=False,checks=[])
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        source=out/'source';source.mkdir();modules={}
        prefixes=('Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner',
                  'Tests/Integration','Docs/StructTrain/AxoneTimeLearner')
        groups=[(ROOT,a.root_commit,[(n,n) for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,*prefixes).decode().splitlines()])]
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        names=git(ROOT/'Bin','ls-tree','-r','--name-only',modules['Bin'],'Configs/SpikeSamples/StructTrain/AxoneTimeLearner').decode().splitlines()
        groups.append((ROOT/'Bin',modules['Bin'],[('Bin/'+n,n) for n in names]))
        parsed=0;total=0
        for repo,head,entries in groups:
            wanted={relative for _,relative in entries}
            listing=git(repo,'ls-tree','-r',head)
            oids=sorted({line.split(b'\t',1)[0].split()[2] for line in listing.splitlines()
                if line.split(b'\t',1)[1].decode() in wanted})
            for start in range(0,len(oids),500):
                git(repo,'-c','fetch.negotiationAlgorithm=noop','fetch','--quiet','--no-tags',
                    '--no-auto-maintenance','--no-write-fetch-head',
                    '--recurse-submodules=no','--filter=blob:none','origin','--stdin',
                    payload=b'\n'.join(oids[start:start+500])+b'\n')
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+n+'\n' for _,n in entries).encode());offset=0
            for name,_ in entries:
                end=raw.index(b'\n',offset);header=raw[offset:end].split()
                need(len(header)==3 and header[1]==b'blob','recovery_missing_blob')
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2
                need(len(content)==size and raw[offset-1:offset]==b'\n' and size<=1024**2,'recovery_blob_size')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content);total+=1
                if name.endswith('.py'):ast.parse(content,filename=name);parsed+=1
            need(offset==len(raw),'recovery_batch_trailing')
        sys.path.insert(0,str(source));sys.path.insert(0,str(source/SCRIPTS))
        import all_span_local_evaluation as evaluation
        from Scripts.StructTrain.AxoneTimeLearner import native_group_control_source as control_source
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as admission
        generated=out/'generated'
        first=evaluation.generate(source,generated);second=evaluation.generate(source,out/'replay')
        need(first==second and len(first)==53,'recovery_source_replay')
        # Unit inputs are the newly generated declarations, never fabricated parents.
        for name,raw in first.items():
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        old_manifest=json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+BASE[4:]+'P6/all-spans-local-m4-evaluation-source-v3/manifest.json'))
        for row in old_manifest['condition_records']:
            old=json.loads((source/row['workspace_path']).read_bytes())
            new=json.loads(first[evaluation.SOURCE+old['id']+'.json'])
            need(new.pop('implementation_recovery')==evaluation.RECOVERY,'recovery_provenance')
            need(old.pop('implementation_recovery')['previous_protocol_id']=='P6-all-spans-local-m4-evaluation-v2',
                 'recovery_previous_implementation_lineage')
            old['training_inputs_workspace_path']=old['training_inputs_workspace_path'].replace('evaluation-v3/','evaluation-v4/')
            need(new==old,'recovery_scientific_configuration_changed:'+old['id'])
        result['checks'].append(dict(id='fifty_v3_designs_equal_v2_except_explicit_recovery_and_namespace',passed=True))
        tests=DATA/'Reviews'/('lineage-evaluation-tests-'+out.name);tests.mkdir()
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',AXONE_LOCAL_PIPELINE_SOURCE_ROOT=str(source),
            AXONE_MAIN_PHASE_SOURCE_ROOT=str(source),AXONE_LOCAL_PIPELINE_TEST_ROOT=str(tests),
            AXONE_LOCAL_GROUP_TEST_ROOT=str(tests),AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT=str(tests),
            TEMP=str(tests),TMP=str(tests))
        for name in ('test_local_evaluation_json_recovery.py','test_local_evaluation_group_publication.py',
                     'test_local_evaluation_pipeline.py','test_local_evaluation_batch.py',
                     'test_local_evaluation_native_groups.py','test_local_evaluation_group_admission.py',
                     'test_main_group_admission.py'):
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/name)],env=env,capture_output=True,timeout=600)
            (out/(name+'.stdout.log')).write_bytes(q.stdout);(out/(name+'.stderr.log')).write_bytes(q.stderr)
            text=q.stderr.decode(errors='replace');count=re.search(r'Ran (\d+) tests?',text)
            need(q.returncode==0 and count and 'skipped=' not in text,'recovery_tests:'+name+':'+text[-2000:])
            result['checks'].append(dict(id=name,tests=int(count[1]),passed=True,models_executed=False))
        own=set(admission.CONTROL_READERS)|set(evaluation.OWN)
        own|={n for n,_ in groups[0][2] if n.startswith('Tests/Integration/') and n.endswith(('.cpp','.h','.inc','CMakeLists.txt'))}
        own|={SCRIPTS+n for n in ('native_group_control_source.py','native_group_control_gate.py',
            'Run-Server15NativeGroupControl.py','run_native_group_control_slot.py','Analyze-Server15NativeGroupControl.py')}
        controls=control_source.generate(ROOT,a.root_commit,DATA,out/'control-generated',git,sorted(own),
            ten_workers=True,source_branch=BRANCH)
        result.update(analysis_complete=True,parsed_python=parsed,source_files=total,source_modules=modules,
            generated_files=sorted(first),control_files=controls['generated'],models_executed=False)
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','parsed_python','source_files','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
