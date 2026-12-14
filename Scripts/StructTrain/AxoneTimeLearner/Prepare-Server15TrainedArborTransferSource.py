"""Materialize exact Git blobs and check fifty P8 declarations on server .15."""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/59-trained-arbor-transfer';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
def need(value,reason):
    if not value:raise RuntimeError(reason)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--branch',choices=(BRANCH,'work/axone_timelearner/90-main-matrix-runtime-recovery',
        'work/axone_timelearner/96-arbor-source-refresh'),default=BRANCH);a=p.parse_args()
    sys.dont_write_bytecode=True;need(socket.gethostname().upper()=='AQUA3060','transfer_server15_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'transfer_fresh_control_namespace');out.mkdir()
    result={'kind':'axone_trained_arbor_transfer_source_preparation','schema_version':1,'analysis_complete':False,
        'models_executed':False,'native_checks_executed':False,'root_commit':a.root_commit,'branch':a.branch,'checks':[],
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.branch);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.branch)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        result['module_commits']=modules;source=out/'source';source.mkdir()
        def location(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def bootstrap(name):
            repo,head,relative=location(name);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(git(repo,'show',head+':'+relative))
        bootstrap(SCRIPTS+'trained_arbor_transfer.py')
        gen=load(source/SCRIPTS/'trained_arbor_transfer.py','trained_arbor_transfer_source');groups={}
        bootstrap(gen.PREVIOUS)
        names=set(gen.source_names(source))
        if a.branch!=BRANCH:
            names|={gen.SOURCE+case+'.json' for case in gen.ids()}|{gen.SOURCE+'manifest.json'}
        for name in sorted(names):
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        parsed=0
        for (repo,head),entries in groups.items():
            wanted={relative for _,relative in entries}
            listing=git(repo,'ls-tree','-r',head)
            oids=sorted({line.split(b'\t',1)[0].split()[2] for line in listing.splitlines()
                if line.split(b'\t',1)[1].decode() in wanted})
            for start in range(0,len(oids),500):
                git(repo,'-c','fetch.negotiationAlgorithm=noop','fetch','--quiet','--no-tags',
                    '--no-auto-maintenance','--no-write-fetch-head','--recurse-submodules=no',
                    '--filter=blob:none','origin','--stdin',payload=b'\n'.join(oids[start:start+500])+b'\n')
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in entries).encode());offset=0
            for name,relative in entries:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','transfer_source_blob_missing:'+name)
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2
                need(len(content)==size and raw[offset-1:offset]==b'\n','transfer_source_blob_truncated')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
                if name.endswith('.py'):ast.parse(content,filename=name);parsed+=1
        before={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        first=gen.generate(source,out/'generated');second=gen.generate(source,out/'repeat')
        need(first==second,'transfer_generation_not_bytewise_repeatable')
        if a.branch!=BRANCH:
            designs={name:raw for name,raw in first.items() if name.startswith(gen.SOURCE)}
            need(len(designs)==51 and all((source/name).read_bytes()==raw for name,raw in designs.items()),
                 'transfer_published_fifty_designs_changed')
            result['checks'].append({'id':'published_fifty_designs_and_index_bytewise_unchanged','passed':True,'files':51})
        result['checks'].append({'id':'repeatable_exact_Git_source_generation','passed':True,'files':len(first)})
        cases=[json.loads(raw) for name,raw in first.items() if name.startswith(gen.SOURCE) and not name.endswith('/manifest.json')]
        need(len(cases)==50 and {c['id'] for c in cases}==set(gen.ids()) and all(c['training_binding'] is None for c in cases),
             'transfer_complete_fifty_unbound_source_cases')
        for c in cases:
            training=gen.read(source/c['training_source_record']['workspace_path']);corpus=gen.read(source/c['corpus_record']['workspace_path'])
            gen.validate(c,training,corpus)
        result['checks'].append({'id':'all_five_durations_exact_inputs_all_ten_outcomes','passed':True,'conditions':50,'planned_windows':150})
        c=next(c for c in cases if c['id']=='span25_uniform_managed')
        training=gen.read(source/c['training_source_record']['workspace_path']);corpus=gen.read(source/c['corpus_record']['workspace_path'])
        mutations=(('duration',lambda v:v.update(span_ms=50)),('one_ulp_source',lambda v:v['source_isi_s'].__setitem__(0,math.nextafter(v['source_isi_s'][0],math.inf))),
            ('drop_negatives',lambda v:v.update(include_failed_training=False)),('runtime_flag',lambda v:v.update(runtime_execution_allowed=True)),
            ('copied_source_ticks',lambda v:v['expected_source_ticks'].__setitem__(0,21)),('threshold_selection',lambda v:v.update(threshold_selection=True)))
        for label,mutate in mutations:
            changed=deepcopy(c);mutate(changed)
            try:gen.validate(changed,training,corpus)
            except RuntimeError:pass
            else:raise RuntimeError('transfer_mutation_accepted:'+label)
            result['checks'].append({'id':'reject_'+label,'passed':True})
        gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','trained_arbor_transfer_gate')
        for protocol,count in (('P8-single-receiver-arbor-binding-v1',8),('P8-trained-arbor-transfer-admission-v1',5)):
            recipe=json.loads(first[BASE+'protocols/'+protocol+'.json']);need(len(gate.declared_tests(recipe,'','all'))==count,'transfer_native_inventory')
            fixture='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
            for name in ('AxoneJsonIdentitySnapshot.h','AxoneEvaluationLineage.h'):
                if name.encode() in (source/fixture).read_bytes():
                    header='Tests/Integration/Support/'+name
                    need(gen.source_record(source,header) in recipe['source_records'],'transfer_current_fixture_header_not_declared:'+name)
        result['checks'].append({'id':'declare_current_fixture_json_ownership_and_lineage_headers','passed':True})
        try:gate.require_executable_recipe(json.loads(first[gen.SOURCE+'manifest.json']))
        except RuntimeError:pass
        else:raise RuntimeError('transfer_source_manifest_allowed_execution')
        result['checks'].append({'id':'five_decoder_and_eight_model_checks_declared_not_executed','passed':True})
        after={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need(before==after,'transfer_source_namespace_changed');result['source_files']=len(before);result['python_AST_files']=parsed
        result['generated_files']=[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(first.items())]
        result['analysis_complete']=True
    except BaseException as error:
        result['error']=str(error);result['traceback']=traceback.format_exc()
    (out/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ('analysis_complete','root_commit','models_executed')}|{'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
