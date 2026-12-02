"""Generate and qualify the P1 matrix dispatcher on .15; never execute a model."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from contextlib import redirect_stdout
from types import SimpleNamespace

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BRANCH='work/axone_timelearner/88-conduction-matrix-dispatch';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(v,r):
    if not v:raise RuntimeError(r)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args,payload=None):
    q=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True,input=payload)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2500:]);return q.stdout
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--mode',choices=('generate','qualify'),required=True)
    p.add_argument('--source-branch',default=BRANCH)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source_required')
    need(re.fullmatch(r'work/axone_timelearner/[0-9]+-[a-z0-9-]+',a.source_branch),'conduction_source_branch_scope')
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_conduction_batch_source_output');out.mkdir()
    result=dict(kind='axone_conduction_matrix_source_preparation',schema_version=1,analysis_complete=False,
        mode=a.mode,root_commit=a.root_commit,source_branch=a.source_branch,producer_sha256=sha(Path(__file__).read_bytes()),models_executed=False,
        cpp_compiled=False,actual_metadata_admission_executed=False,actual_ten_worker_control_executed=False,
        conduction_matrix_executed=False,new_raw_CSV_analyses=0,unit_tests=0)
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.source_branch)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.source_branch)
        modules={n:git(ROOT,'ls-tree',a.root_commit,n).decode().split()[2] for n in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for n in modules:git(ROOT/n,'fetch','--quiet','--no-recurse-submodules','origin',a.source_branch)
        source=out/'source';source.mkdir()
        raw=git(ROOT,'show',a.root_commit+':'+SCRIPTS+'conduction_operating_envelope.py')
        path=source/SCRIPTS/'conduction_operating_envelope.py';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        e=module('conduction_batch_source_generator',path)
        names=set(e.OWN)|{e.source_name(s) for s in e.SPANS}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,
            'Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        config=e.BASE+'protocols/P1-conduction-matrix-dispatch-v1.json'
        if a.mode=='qualify':names.add(config)
        def locate(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        grouped={};parsed=0
        for name in sorted(names):
            repo,head,relative=locate(name);grouped.setdefault((repo,head),[]).append((name,relative))
        for (repo,head),rows in grouped.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split()
                need(len(header)==3 and header[1]==b'blob','conduction_batch_missing_source:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','conduction_batch_truncated_blob')
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
            need(offset==len(raw),'conduction_batch_trailing_blobs')
        need((source/SCRIPTS/'Prepare-Server15ConductionBatchSource.py').read_bytes()==Path(__file__).read_bytes(),
            'conduction_batch_unregistered_preparer')
        before={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.AxoneTimeLearner import conduction_matrix as m
        first=e.generate(source,out/'generated');second=e.generate(source,out/'replay')
        value=e.encoded(m.configuration(source));first[config]=second[config]=value
        for folder in ('generated','replay'):
            target=out/folder/config;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(value)
        need(first==second and len(first)==472,'conduction_batch_exact_generation')
        scientific=[(name,raw) for name,raw in first.items() if '/cases/' in name]
        request=''.join(modules['Bin']+':'+name[4:]+'\n' for name,_ in scientific).encode()
        raw=git(ROOT/'Bin','cat-file','--batch',payload=request);offset=0
        for name,expected in scientific:
            end=raw.index(b'\n',offset);header=raw[offset:end].split()
            need(len(header)==3 and header[1]==b'blob','conduction_batch_missing_scientific_condition')
            size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
            need(payload==expected and raw[offset-1:offset]==b'\n','conduction_batch_scientific_condition_changed')
        need(len(scientific)==468 and offset==len(raw),'conduction_batch_scientific_inventory')
        result.update(source_files=len(before),parsed_python=parsed,module_commits=modules,generated_files=472,
            unchanged_scientific_conditions=468,exact_replay=True)
        if a.mode=='qualify':
            need((source/config).read_bytes()==value,'conduction_batch_published_configuration_changed')
            scratch=DATA/'Temporary'/('conduction-batch-'+out.name);scratch.mkdir(parents=True)
            env=dict(os.environ,AXONE_CONDUCTION_SOURCE_ROOT=str(source),AXONE_MAIN_PHASE_SOURCE_ROOT=str(source),TEMP=str(scratch),TMP=str(scratch))
            checks=[]
            for name,count in (('test_conduction_operating_envelope.py',16),('test_conduction_runtime.py',23),
                ('test_main_group_admission.py',26),('test_conduction_native_groups.py',21),('test_conduction_matrix.py',27)):
                q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/name)],capture_output=True,env=env,timeout=180)
                (out/(name+'.stdout.log')).write_bytes(q.stdout);(out/(name+'.stderr.log')).write_bytes(q.stderr)
                need(q.returncode==0 and ('Ran '+str(count)+' tests').encode() in q.stderr and b'skipped=' not in q.stderr,
                    'conduction_batch_tests_failed:'+name+':'+q.stderr.decode(errors='replace')[-3500:])
                checks.append(dict(file=name,tests=count,passed=True))
            seal=module('conduction_batch_source_seal',source/SCRIPTS/'Seal-Server15Attempt.py')
            pointer=DATA/'Seals/conduction-groups-source-eb74e0d7-01/pointer.archive.json'
            with redirect_stdout(io.StringIO()):
                seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,
                    maximum_bytes=64*1024**3,maximum_files=1000000))
            prior=json.loads(pointer.read_bytes())
            need(prior['manifest']['sha256']=='b3c9d28a394398bb6c78e79a76fbd533f95560658a34aa06df964a7391423286' and
                prior['status']['analysis_complete'] is True,'conduction_batch_prior_qualification_changed')
            old=DATA/prior['attempt_relative'];unchanged=[]
            retained=[SCRIPTS+n for n in ('conduction_envelope_audit.py','Analyze-Server15ConductionEnvelope.py',
                'Analyze-Server15Conduction.py','Analyze-Server15Factory.py','Analyze-Server15RecoveryFollowup.py')]
            retained+=['Scripts/StructTrain/TimeLearner/model_identity.py','Scripts/StructTrain/TimeLearner/native_evidence.py',
                'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp',e.BASE+'P1/recovery-alternative-profile-v1.json']
            for n in retained:
                raw=(source/n).read_bytes()
                need(raw==(old/'source'/n).read_bytes(),'conduction_batch_prior_reader_changed:'+n)
                unchanged.append(dict(path=n,sha256=sha(raw)))
            legacy=json.loads((old/'legacy-reader-regression.json').read_bytes())
            need(legacy['conditions']==90 and legacy['model_executed'] is False,'conduction_batch_prior_legacy_scope')
            result.update(unit_tests=sum(v['tests'] for v in checks),checks=checks,
                previous_90_trace_regression_reused_after_unchanged_reader_hash_check=True,
                previous_legacy_archive_manifest_sha256=prior['manifest']['sha256'],unchanged_independent_reader_sources=unchanged)
        need(before=={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},
            'conduction_batch_source_mutated')
        records={n:e.source_record(source,n) for n in sorted(names)}
        records.update({n:e.source_record(out/'generated',n) for n in sorted(first)})
        declaration=dict(kind='axone_conduction_matrix_source_declaration',schema_version=1,runtime_execution_allowed=False,
            conditions=468,source_records=list(records.values()),models_executed=False,
            actual_metadata_and_current_ten_control_still_required=True,full_matrix_executed=False)
        raw=e.encoded(declaration);need(len(raw)<=1024**2,'conduction_batch_source_declaration_limit')
        (out/'P1-conduction-matrix-source-v1.json').write_bytes(raw)
        result.update(analysis_complete=True,source_declaration=dict(bytes=len(raw),sha256=sha(raw)))
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','mode','unit_tests','generated_files','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
