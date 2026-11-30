"""Freeze fifty P6 source declarations and check data/guards on server .15."""
from __future__ import annotations
import argparse
import ast
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/41-five-duration-evaluation';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
def need(value,reason):
    if not value:raise RuntimeError(reason)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_and_exact_source_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_P6_source_namespace_required');out.mkdir()
    result={'kind':'axone_all_spans_local_m4_evaluation_source_preparation','schema_version':1,'analysis_complete':False,
        'models_executed':False,'native_controller_started':False,'runtime_binding_created':False,'root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'checks':[]}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        source=out/'source';source.mkdir()
        def location(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def bootstrap(name):
            repo,head,relative=location(name);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(git(repo,'show',head+':'+relative))
        for name in (SCRIPTS+'all_span_local_evaluation.py',SCRIPTS+'main_evaluation_lineage.py',SCRIPTS+'main_capacity.py',
                     SCRIPTS+'main_execution_budget.py',BASE+'P5/all-spans-local-m4-source-v1/manifest.json'):bootstrap(name)
        gen=load(source/SCRIPTS/'all_span_local_evaluation.py','all_span_eval_source_generator');names=gen.source_names(source);groups={}
        for name in names:
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        parsed=0
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','P6_source_blob_missing')
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2;need(len(content)==size and raw[offset-1:offset]==b'\n','P6_source_blob_truncated')
                if name.endswith('.py'):ast.parse(content,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
            need(offset==len(raw),'P6_source_batch_trailing_bytes')
        first=gen.generate(source,out/'generated');second=gen.generate(source,out/'replay')
        need(first==second and len(first)==53,'P6_source_not_reproducible')
        result['checks'].append({'id':'replay_fifty_P6_configs_manifest_and_two_contracts','passed':True})
        prototypes=[json.loads(raw) for name,raw in first.items() if name.startswith(gen.SOURCE) and not name.endswith('/manifest.json')]
        need(len(prototypes)==50 and all(c['runtime_execution_allowed'] is False and c['training_inputs_record'] is None for c in prototypes),'P6_source_fifty_unbound')
        for c in prototypes:
            training=gen.h.read(source/c['training_source_configuration_record']['workspace_path']);corpus=gen.h.read(source/c['corpus_workspace_path'])
            gen.validate(c,training,corpus,True)
        result['checks'].append({'id':'exact_five_duration_training_and_corpus_vectors_for_all_fifty','passed':True})
        first_case=next(c for c in prototypes if c['id']=='span25_uniform_managed')
        training=gen.h.read(source/first_case['training_source_configuration_record']['workspace_path']);corpus=gen.h.read(source/first_case['corpus_workspace_path'])
        for label,mutate in (
            ('changed_duration',lambda c:c.update(span_ms=50)),
            ('changed_input_last_bit',lambda c:c['source_isi_s'].__setitem__(0,math.nextafter(c['source_isi_s'][0],math.inf))),
            ('Test_used_for_selection',lambda c:c.update(test_used_for_selection=True))):
            changed=deepcopy(first_case);mutate(changed)
            try:gen.validate(changed,training,corpus,True)
            except RuntimeError:pass
            else:raise RuntimeError('P6_mutation_accepted:'+label)
            result['checks'].append({'id':'reject_'+label,'passed':True})
        gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','all_span_eval_source_gate')
        declaration=json.loads(first[BASE+'protocols/P6-all-spans-local-m4-evaluation-source-v1.json'])
        try:gate.require_executable_recipe(declaration)
        except RuntimeError as error:need(str(error)=='source_declaration_is_not_executable','P6_source_wrong_refusal')
        else:raise RuntimeError('P6_source_declaration_was_executable')
        result['checks'].append({'id':'reject_source_declaration_before_native_dispatch','passed':True})
        admission=json.loads(first[BASE+'protocols/P6-all-spans-local-m4-evaluation-admission-v1.json'])
        need(len(gate.declared_tests(admission,'','all'))==5,'P6_five_metadata_checks_not_declared')
        result['checks'].append({'id':'declare_five_Cpp_decoder_checks_without_model','passed':True})
        seal=load(source/SCRIPTS/'Seal-Server15Attempt.py','all_span_eval_source_archive')
        for label,native in (('canonical_two','canonical-pilot-full-379222ec-01'),('common_fourteen','common-conditions-full-89d084b1-01')):
            try:
                with redirect_stdout(io.StringIO()):
                    gen.parent(DATA,DATA/f'Seals/{native}/pointer.archive.json',
                        DATA/'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json',
                        DATA/'Seals/cold-feedback-full-fb3d6681-01-analysis-01/pointer.archive.json',seal)
            except RuntimeError as error:need(str(error)=='local_eval_real_full_span_training_required','P6_wrong_actual_parent_refusal:'+str(error))
            else:raise RuntimeError('P6_accepted_wrong_actual_training_parent')
            result['checks'].append({'id':'reject_real_closed_'+label+'_as_P5_span_batch','passed':True})
        claims=load(source/SCRIPTS/'main_evaluation_claim.py','all_span_eval_source_claims')
        registry=out/'unit-only-claims';registry.mkdir()
        binding={'case_id':'span25_unit','native_pointer':{'manifest_sha256':'1'*64},'archive':{'raw_sha256':'2'*64}}
        claims.acquire(registry,'span25_unit',binding,'a'*40,'unit-first',protocol_id=gen.PROTOCOL)
        try:claims.acquire(registry,'span25_unit',binding,'b'*40,'unit-metadata-change',protocol_id=gen.PROTOCOL)
        except ValueError as error:need(str(error)=='main_eval_primary_already_claimed_no_retry','P6_claim_wrong_refusal')
        else:raise RuntimeError('P6_metadata_change_released_primary_claim')
        result['checks'].append({'id':'metadata_change_cannot_repeat_local_P6_primary_unit','passed':True})
        need(len(result['checks'])==10 and all(c['passed'] for c in result['checks']),'P6_source_check_inventory')
        bundle=out/'all-span-local-evaluation-source-v1.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:
            for name in sorted(first):z.write(out/'generated'/name,name)
        result.update(analysis_complete=True,source_modules=modules,parsed_python=parsed,tests_run=10,skipped=0,errors=0,
            condition_count=50,maximum_evaluation_windows=15850,files=sorted(first),replay_bytewise_equal=True,
            bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','tests_run','parsed_python','condition_count','bundle','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
