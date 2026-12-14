"""Materialize published Python analysis sources and own one real P5 journal reader."""
from __future__ import annotations

import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');BRANCH='work/axone_timelearner/86-local-feedback-all-spans'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/';BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/analysis/'
CONFIG=BASE+'P5-local-feedback-span480-v1.json'
SUMMARY=BASE+'P5-local-feedback-all-spans-summary-v1.json'
GIB=1024**3;META=128*1024**2


def need(v,reason):
    if not v:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def write(path,value):
    with Path(path).open('xb') as f:f.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True,input=payload)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2500:]);return p.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--mode',choices=('span480','summary'),default='span480')
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source_required')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_mechanism_source_output_required');out.mkdir()
    result={'kind':'axone_local_feedback_mechanism_execution','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'producer_sha256':sha(Path(__file__).read_bytes()),'models_executed':False,
        'native_build_started':False,'raw_waveforms_reaudited':False,'classification_evaluated':False,'threshold_bootstrap_cause_isolated':False}
    target=None;seal=None
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for m in modules:git(ROOT/m,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        names={n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner',SCRIPTS).decode().splitlines() if n.endswith('.py')}
        selected_config=SUMMARY if a.mode=='summary' else CONFIG
        names|={selected_config,BASE+'P5-local-feedback-span200-v1.json',
                'Docs/StructTrain/AxoneTimeLearner/LocalFeedbackAllSpansProtocol.ru.md'}
        source=out/'source';source.mkdir();groups={}
        for name in sorted(names):
            repo,head,relative=(ROOT/'Bin',modules['Bin'],name[4:]) if name.startswith('Bin/') else (ROOT,a.root_commit,name)
            groups.setdefault((repo,head),[]).append((name,relative))
        records={};parsed=0
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','mechanism_source_blob_missing')
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','mechanism_source_blob_truncated')
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                records[name]={'bytes':size,'sha256':sha(payload)}
            need(offset==len(raw),'mechanism_source_trailing_bytes')
        manifest=out/'source-inventory.json';write(manifest,{'kind':'axone_local_feedback_mechanism_source_inventory','root_commit':a.root_commit,
            'module_commits':modules,'source_records':records,'neuronal_model_execution_qualified':False})
        result.update(source_files=len(records),parsed_python=parsed,module_commits=modules)
        env=dict(os.environ,AXONE_MECHANISM_SOURCE_ROOT=str(source));checks=[]
        tests=[('test_local_feedback_mechanism.py',8),('test_feedback_mechanism_driver.py',8)]
        if a.mode=='summary':tests.append(('test_feedback_mechanism_aggregation.py',9))
        for script,count in tests:
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/script)],capture_output=True,env=env,timeout=120)
            (out/(script+'.stdout.log')).write_bytes(q.stdout);(out/(script+'.stderr.log')).write_bytes(q.stderr)
            need(q.returncode==0 and ('Ran '+str(count)+' tests').encode() in q.stderr and b'skipped=' not in q.stderr,
                'mechanism_qualification_failed:'+script+':'+q.stderr.decode(errors='replace')[-3000:])
            checks.append({'script':script,'tests':count,'passed':True})
        result['checks']=checks
        need((source/SCRIPTS/'Prepare-Server15FeedbackMechanism.py').read_bytes()==Path(__file__).read_bytes(),'mechanism_preparer_not_published')
        sys.path.insert(0,str(source));sys.path.insert(0,str(source/SCRIPTS))
        driver=load('mechanism_driver',source/SCRIPTS/'Analyze-Server15LocalFeedbackMechanism.py')
        driver.source_inventory(source,json.loads(manifest.read_bytes()))
        seal=load('mechanism_archive',source/SCRIPTS/'Seal-Server15Attempt.py');seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
        target=DATA/'Experiments'/('local-feedback-'+('all-spans' if a.mode=='summary' else 'span480')+'-'+a.root_commit[:8]+'-01')
        need(not target.exists() and shutil.disk_usage(DATA).free>=64*GIB+META,'mechanism_fresh_data_and_disk_required');target.mkdir()
        from windows_owned_worker import OwnedWorker
        arguments=['--source-root',str(source),'--source-manifest',str(manifest),'--configuration',selected_config,'--data-root',str(DATA),'--output',str(target/'analysis')]
        entry='Aggregate-Server15LocalFeedbackMechanism.py' if a.mode=='summary' else 'Analyze-Server15LocalFeedbackMechanism.py'
        with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/entry,arguments=arguments,
            output=target/'reader-job',memory_bytes=2*GIB,maximum_processes=4,maximum_wall_seconds=1800) as worker:
            stop=None
            while True:
                used=sum(p.stat().st_size for p in target.rglob('*') if p.is_file())
                if used>=META-4*1024**2 or shutil.disk_usage(DATA).free<64*GIB:stop='mechanism_output_or_disk_threshold'
                job=worker.cancel() if stop else worker.poll()
                if job is not None:break
                time.sleep(.25)
        result.update(reader_job=job,stop_reason=stop)
        need(job['all_processes_closed'] is True and job['validity']=='valid' and job['execution']=='completed' and job['returncode']==0 and stop is None,
            'mechanism_actual_reader_failed')
        analysis=json.loads((target/'analysis/result.json').read_bytes())
        count=40 if a.mode=='summary' else 8
        need(analysis['analysis_complete'] is True and analysis['root_commit']==a.root_commit and len(analysis['conditions'])==count,
            'mechanism_analysis_incomplete')
        driver.source_inventory(source,json.loads(manifest.read_bytes()))
        result.update(analysis_complete=True,conditions=count,mode=a.mode,learning_windows=analysis['learning_windows'],analysis_result_sha256=sha((target/'analysis/result.json').read_bytes()))
    except Exception:result['error']=traceback.format_exc()
    write(out/'result.json',result)
    if target is not None and target.exists():
        for p in out.iterdir():
            if p.is_file():shutil.copy2(p,target/p.name)
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=target,role='analysis',seal_id=target.name,maximum_bytes=META,maximum_files=10000))
            seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=DATA/'Seals'/target.name/'pointer.archive.json',maximum_bytes=META,maximum_files=10000))
    print(json.dumps({key:result.get(key) for key in ('analysis_complete','conditions','learning_windows','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
