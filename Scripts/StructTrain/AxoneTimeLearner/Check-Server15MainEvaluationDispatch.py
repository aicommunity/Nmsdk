"""Check real admission selection and atomic P6 claims; never run a model."""
from __future__ import annotations
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import copy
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

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\076e0260')
CANDIDATE=Path(r'C:\Projects\nmsdk-axone-sdks\fb3d6681')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BRANCH='work/axone_timelearner/39-local-feedback-observer'
OLD='076e0260e18ee2c1fbfcb40d5bd808868ee4ce65'
FILES=('bind_main_axone_training.py','bind_main_axone_evaluation.py','generate_main_axone_evaluation_source.py',
       'main_evaluation_claim.py','main_evaluation_lineage.py','main_capacity.py','main_execution_budget.py',
       'run_main_axone_evaluation_case.py')

def need(value,reason):
    if not value:raise RuntimeError(reason)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def git(*args):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
             GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    return subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(ROOT),*args],env=env)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_and_exact_source_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_dispatch_check_required');out.mkdir()
    result={'kind':'axone_main_evaluation_dispatch_source_check','schema_version':1,'complete':False,
            'models_executed':False,'native_controller_started':False,'P6_evaluation_accepted':False,
            'root_commit':a.root_commit,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'checks':[]}
    try:
        git('fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        scripts=out/'source'/SCRIPTS;scripts.mkdir(parents=True)
        for name in FILES:
            raw=git('show',a.root_commit+':'+SCRIPTS+name);ast.parse(raw,filename=name);(scripts/name).write_bytes(raw)
        sys.path.insert(0,str(scripts));sys.path.insert(0,str(SDK))
        os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
        import bind_main_axone_training as training
        import bind_main_axone_evaluation as evaluation
        import generate_main_axone_evaluation_source as generator
        import main_evaluation_claim as claims
        seal=load(SDK/(SCRIPTS+'Seal-Server15Attempt.py'),'actual_dispatch_admission_archive')
        p4=DATA/'Seals/main-axone-admission-full-076e0260-01/pointer.archive.json'
        p6=DATA/'Seals/main-evaluation-admission-full-076e0260-01/pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            native4,proof4=training.declaration_admission(SDK,ROOT,OLD,DATA,p4,seal)
            native6,proof6=evaluation.declaration_admission(SDK,ROOT,OLD,DATA,p6,seal,generator)
        result['checks'] += [{'id':'accept_real_nine_case_P4_v4','passed':True,'manifest_sha256':native4['manifest']['sha256']},
                             {'id':'accept_real_nine_case_P6_v7_actual_prefix','passed':True,'manifest_sha256':native6['manifest']['sha256']}]
        for name,action,prefix in (
            ('reject_P4_as_P6_admission',lambda:evaluation.declaration_admission(SDK,ROOT,OLD,DATA,p4,seal,generator),'main_eval_binding_full_nine_case_admission_required'),
            ('reject_P6_as_P4_admission',lambda:training.declaration_admission(SDK,ROOT,OLD,DATA,p6,seal),'main_binding_wrong_declaration_admission'),
            ('reject_old_P6_for_changed_library_tree',lambda:evaluation.declaration_admission(CANDIDATE,ROOT,'fb3d668121eb8342a1738aab334d40469a2c33fd',DATA,p6,seal,generator),
             'main_eval_binding_library_tree_changed:Libraries/Nmsdk-PulseLib')):
            try:
                with redirect_stdout(io.StringIO()):action()
            except (RuntimeError,ValueError) as error:
                need(str(error)==prefix,'wrong_rejection_reason:'+name+':'+str(error));rejection=str(error)
            else:raise RuntimeError('incorrect_real_admission_accepted:'+name)
            result['checks'].append({'id':name,'passed':True,'rejection':rejection})
        # Filesystem-only unit data: these are not fabricated native parents.
        registry=out/'unit-claims';registry.mkdir()
        binding={'case_id':'unit_case','native_pointer':{'manifest_sha256':'1'*64},'archive':{'raw_sha256':'2'*64}}
        roots=('a'*40,'b'*40)
        def claim_one(i):
            try:return {'outcome':'claimed','path':str(claims.acquire(registry,'unit_case',binding,roots[i%2],f'unit-{i}'))}
            except ValueError as error:return {'outcome':str(error)}
        with ThreadPoolExecutor(max_workers=8) as pool:race=list(pool.map(claim_one,range(8)))
        need(sum(r['outcome']=='claimed' for r in race)==1 and
             sum(r['outcome']=='main_eval_primary_already_claimed_no_retry' for r in race)==7,'primary_claim_not_atomic')
        result['checks'].append({'id':'eight_racing_claimants_one_winner_across_metadata_roots','passed':True})
        key,identity=claims.primary_identity('unit_case',binding)
        need((registry/key/'claim.json').is_file() and identity['training_native_manifest_sha256']=='1'*64,'primary_claim_identity_changed')
        for label,field in (('new_native_manifest','native_pointer'),('new_archive','archive')):
            other=copy.deepcopy(binding)
            other[field]['manifest_sha256' if field=='native_pointer' else 'raw_sha256']='3'*64
            need(claims.acquire(registry,'unit_case',other,roots[0],'unit-'+label.replace('_','-')).is_file(),'different_parent_not_distinct')
            result['checks'].append({'id':label+'_is_distinct','passed':True})
        crash=copy.deepcopy(binding);crash['archive']['raw_sha256']='4'*64
        crash_key,_=claims.primary_identity('unit_case',crash);(registry/crash_key).mkdir()
        try:claims.acquire(registry,'unit_case',crash,roots[1],'unit-after-owner-loss')
        except ValueError as error:need(str(error)=='main_eval_primary_already_claimed_no_retry','crashed_claim_wrong_rejection')
        else:raise RuntimeError('owner_loss_released_primary_claim')
        result['checks'].append({'id':'missing_owner_record_does_not_release_claim','passed':True})
        before={p.name for p in registry.iterdir()}
        try:claims.acquire(registry,'../bad',binding,roots[0],'unit-invalid')
        except ValueError:pass
        else:raise RuntimeError('invalid_claim_identity_accepted')
        need({p.name for p in registry.iterdir()}==before,'invalid_identity_created_claim')
        result['checks'].append({'id':'invalid_identity_rejected_before_writing','passed':True})
        need(len(result['checks'])==10 and all(r['passed'] is True for r in result['checks']),'dispatch_source_check_inventory')
        result.update(complete=True,parsed_python=len(FILES),tests_run=10,skipped=0,errors=0,
                      claim_tests_scope='Local filesystem concurrency and no-replay semantics only; no native provenance fixtures.')
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({key:result.get(key) for key in ('complete','tests_run','parsed_python','models_executed','error')}))
    return 0 if result['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
