"""Freeze exact archive sources and check declarations only; never run C++."""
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
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/45-arbor-archive';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value:raise ValueError(reason)


def git(repo,*args):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'arbor_archive_server15_exact_root_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'arbor_archive_fresh_source_namespace_required');out.mkdir()
    result={'kind':'axone_arbor_archive_source_preparation','schema_version':1,'analysis_complete':False,
        'models_executed':False,'cpp_compiled':False,'native_tests_executed':False,'actual_native_cases_completed':0,
        'root_commit':a.root_commit,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'checks':[]}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={name:git(ROOT,'ls-tree',a.root_commit,name).decode().split()[2] for name in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        git(ROOT/'Libraries/Nmsdk-PulseLib','fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        source=out/'source';source.mkdir();records=[]
        def copy(name):
            repo,head,relative=ROOT,a.root_commit,name
            for prefix,module_head in modules.items():
                if name.startswith(prefix+'/'):repo,head,relative=ROOT/prefix,module_head,name[len(prefix)+1:];break
            raw=git(repo,'show',head+':'+relative);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            if name.endswith('.py'):ast.parse(raw,filename=name)
            records.append({'workspace_path':name,'repository_commit':head,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        copy(SCRIPTS+'generate_arbor_archive_contract.py');copy(SCRIPTS+'Prepare-Server15ArborArchiveSource.py')
        need((source/SCRIPTS/'Prepare-Server15ArborArchiveSource.py').read_bytes()==Path(__file__).read_bytes(),'arbor_archive_unregistered_preparer')
        gen=load(source/SCRIPTS/'generate_arbor_archive_contract.py','arbor_archive_contract_generator')
        for name in gen.CODE:copy(name)
        first=gen.generate(source,out/'generated');second=gen.generate(source,out/'replay');need(first==second,'arbor_archive_contract_not_reproducible')
        result['checks'].append({'id':'reproduce_arbor_archive_contract_exact_bytes','passed':True})
        contract=json.loads(first);gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','arbor_archive_native_declarations')
        need(gate.declared_tests(contract,'','all')==contract['expected_test_ids'] and len(contract['expected_test_ids'])==13,'arbor_archive_full_13_case_gate_inventory')
        result['checks'].append({'id':'all_13_actual_cpp_declarations_accepted_by_gate_parser','passed':True})
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            need(len(raw)==record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==record['canonical_lf_sha256'],'arbor_archive_code_hash_changed')
        result['checks'].append({'id':'exact_registered_code_records_match_published_blobs','passed':True})
        result.update(analysis_complete=True,python_ast_checked=3,source_records=records,source_modules=modules,
            contract={'workspace_path':gen.OUTPUT,'bytes':len(first),'sha256':hashlib.sha256(first).hexdigest()},
            native_case_count=13,production_status='uncompiled child branch; declaration checks are not native execution')
    except Exception:result.update(analysis_complete=False,failure=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'checks':len(result['checks']),'models_executed':False,'failure':result.get('failure')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
