"""Freeze, regenerate and qualify P1 declarations on .15 without running C++."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
BRANCH='work/axone_timelearner/83-conduction-operating-envelope';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(v,reason):
    if not v:raise RuntimeError(reason)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def git(repo,*args,payload=None):
    q=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True,input=payload)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2500:]);return q.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source_required')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_conduction_source_namespace');out.mkdir()
    result={'kind':'axone_conduction_operating_envelope_source_preparation','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'producer_sha256':digest(Path(__file__).read_bytes()),'models_executed':False,
        'native_build_started':False,'native_metadata_checks_executed':False,'scientific_matrix_complete':False}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for m in modules:git(ROOT/m,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        def locate(name):
            for m,head in modules.items():
                if name.startswith(m+'/'):return ROOT/m,head,name[len(m)+1:]
            return ROOT,a.root_commit,name
        source=out/'source';source.mkdir()
        def bootstrap(name):
            repo,head,relative=locate(name);raw=git(repo,'show',head+':'+relative)
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        bootstrap(SCRIPTS+'conduction_operating_envelope.py')
        gen=load('conduction_source_generator',source/SCRIPTS/'conduction_operating_envelope.py')
        names=set(gen.OWN)|{gen.source_name(s) for s in gen.SPANS};parsed=0;groups={}
        for name in sorted(names):
            repo,head,relative=locate(name);groups.setdefault((repo,head),[]).append((name,relative))
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','conduction_missing_source_blob:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','conduction_truncated_source_blob')
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
            need(offset==len(raw),'conduction_trailing_source_bytes')
        before={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        first=gen.generate(source,out/'generated');second=gen.generate(source,out/'replay')
        need(first==second and len(first)==471,'conduction_generation_not_exactly_reproducible')
        env=dict(os.environ,AXONE_CONDUCTION_SOURCE_ROOT=str(source))
        q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'test_conduction_operating_envelope.py')],capture_output=True,env=env,timeout=120)
        (out/'tests.stdout.log').write_bytes(q.stdout);(out/'tests.stderr.log').write_bytes(q.stderr)
        need(q.returncode==0 and b'Ran 16 tests' in q.stderr and b'skipped=' not in q.stderr,'conduction_source_tests_failed:'+q.stderr.decode(errors='replace')[-4000:])
        recipe=json.loads(first[gen.PROTOCOL]);admission=json.loads(first[gen.ADMISSION])
        gate=load('conduction_source_gate',source/SCRIPTS/'Run-Server15NativeGate.py')
        cpp=(source/'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp').read_text(encoding='utf-8')
        need(len(gate.declared_tests(recipe,cpp,'all'))==468 and len(gate.declared_tests(admission,cpp,'all'))==5,
            'conduction_native_declaration_inventory')
        need('INSTANTIATE_TEST_SUITE_P(P1OperatingEnvelope' in cpp and all(name.split('.')[-1] in cpp for name in admission['expected_test_ids']),
            'conduction_cpp_declarations_missing')
        after={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        need(before==after,'conduction_source_mutated')
        records=[gen.source_record(source,n) for n in sorted(names)]+[gen.source_record(out/'generated',n) for n in sorted(first)]
        declaration={'kind':'axone_conduction_operating_envelope_source_declaration','schema_version':1,'runtime_execution_allowed':False,
            'conditions':468,'cold_repeat_groups':156,'new_native_conditions_executed':0,'source_records':records,
            'target_maximum_native_workers':10,'three_cold_repeats_are_not_random_replicates':True,
            'Cpp_build_and_real_metadata_admission_still_required':True,'scientific_matrix_complete':False}
        encoded=gen.encoded(declaration);need(len(encoded)<=1024**2,'conduction_source_declaration_size')
        (out/'P1-operating-envelope-source-v1.json').write_bytes(encoded)
        result.update(analysis_complete=True,module_commits=modules,source_files=len(before),parsed_python=parsed,
            unit_tests=16,skipped=0,conditions=468,cold_repeat_groups=156,family_counts=recipe['family_counts'],
            generated_files=471,exact_replay=True,source_declaration={'bytes':len(encoded),'sha256':digest(encoded)})
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({key:result.get(key) for key in ('analysis_complete','unit_tests','conditions','generated_files','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
