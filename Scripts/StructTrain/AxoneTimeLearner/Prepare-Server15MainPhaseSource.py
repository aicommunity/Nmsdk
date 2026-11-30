"""Freeze main phase dispatch and regression contracts; execute no neuron model."""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/52-main-phase-dispatch';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/';PROTOCOLS=BASE+'protocols/'
OWN=[SCRIPTS+n for n in ('Prepare-Server15MainPhaseSource.py','main_canonical_phase.py','run_main_axone_case.py',
    'run_main_axone_canonical_case.py','test_main_phase_dispatch.py','bind_main_axone_training.py',
    'Analyze-Server15MainTraining.py','main_training_audit.py','main_evaluation_lineage.py',
    'test_main_execution.py','main_execution_budget.py','main_capacity.py',
    'Analyze-Server15LocalFeedbackM4Control.py','Run-Server15NativeGate.py','Seal-Server15Attempt.py')]
OWN+=['Docs/StructTrain/AxoneTimeLearner/MainPhaseDispatchProtocol.ru.md']


def need(value,reason):
    if not value:raise RuntimeError(reason)


def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060','main_phase_source_server15_only')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_main_phase_source_output_required');out.mkdir()
    result={'kind':'axone_main_phase_source_preparation','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'models_executed':False,'scientific_phase_created':False,'runtime_bindings_created':False,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={name:git(ROOT,'ls-tree',a.root_commit,name).decode().split()[2] for name in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for prefix in modules:git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        def location(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def blob(name):
            repo,head,relative=location(name);return git(repo,'show',head+':'+relative)
        old_main=json.loads(blob(PROTOCOLS+'P4-main-axone-admission-v5.json'))
        old_control=json.loads(blob(PROTOCOLS+'P5-local-m4-observer-control-v1.json'))
        manifest=json.loads(blob(BASE+'P4/main-matrix-inputs-v1/manifest.json'))
        source=out/'source';source.mkdir();names=set(OWN)
        for recipe in (old_main,old_control):names.update(r['workspace_path'] for r in recipe['source_records'])
        for row in manifest['cases']:
            if '/axone_' in row['workspace_path']:names.add(row['workspace_path'])
        groups={}
        for name in names:
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        records={};parsed=0
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','main_phase_source_blob_missing')
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2
                need(len(content)==size and raw[offset-1:offset]==b'\n','main_phase_source_blob_truncated')
                if name.endswith('.py'):ast.parse(content,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
                canonical=content.replace(b'\r\n',b'\n');records[name]={'workspace_path':name,'canonical_lf_bytes':len(canonical),
                    'canonical_lf_sha256':hashlib.sha256(canonical).hexdigest()}
        need((source/SCRIPTS/'Prepare-Server15MainPhaseSource.py').read_bytes()==Path(__file__).read_bytes(),'main_phase_unregistered_preparer')
        phase=load(source/SCRIPTS/'main_canonical_phase.py','main_phase_source_inventory')
        actual={}
        for case in phase.all_ids():actual[case]=json.loads((source/(BASE+'P4/main-matrix-inputs-v1/'+case+'.json')).read_bytes())
        need(len(actual)==260 and sum(c['initial_state']['seed_index'] is None for c in actual.values())==60,'main_phase_actual_input_inventory')
        native=deepcopy(old_main);native.update(protocol_id='P4-main-axone-admission-v6',source_records=[records[n] for n in sorted(names)])
        control=deepcopy(old_control);control.update(protocol_id='P5-local-m4-observer-control-v2',source_records=native['source_records'])
        declaration={'kind':'axone_main_training_source_declaration','schema_version':1,'protocol_id':'P4-main-phase-dispatch-source-v1',
            'runtime_execution_allowed':False,'test_target':'Test_PulseLib_StorageComponents','canonical_cases':sorted(phase.canonical_ids()),
            'heterogeneous_cases':sorted(phase.all_ids()-phase.canonical_ids()),'source_records':native['source_records'],
            'expected_test_ids':['P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+case for case in sorted(phase.all_ids())],
            'scientific_phase_created':False,'models_executed':False}
        generated={PROTOCOLS+'P4-main-axone-admission-v6.json':encoded(native),
            PROTOCOLS+'P5-local-m4-observer-control-v2.json':encoded(control),
            PROTOCOLS+'P4-main-phase-dispatch-source-v1.json':encoded(declaration)}
        gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','main_phase_source_native_declarations')
        need(len(gate.declared_tests(native,'','all'))==9 and len(gate.declared_tests(control,'','all'))==1,'main_phase_native_declaration_inventory')
        try:gate.require_executable_recipe(declaration)
        except RuntimeError as error:need(str(error)=='source_declaration_is_not_executable','main_phase_wrong_source_refusal')
        else:raise RuntimeError('main_phase_source_declaration_dispatched')
        test_root=out/'metadata-unit-tests';test_root.mkdir()
        env=dict(os.environ,AXONE_MAIN_EXECUTION_TEST_ROOT=str(test_root),AXONE_MAIN_PHASE_SOURCE_ROOT=str(source))
        test=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'test_main_phase_dispatch.py')],capture_output=True,env=env,timeout=600)
        (out/'unit.stdout.log').write_bytes(test.stdout);(out/'unit.stderr.log').write_bytes(test.stderr)
        need(test.returncode==0 and b'Ran 10 tests' in test.stderr and b'skipped=' not in test.stderr,
            'main_phase_metadata_units_failed:'+test.stderr.decode(errors='replace')[-4000:])
        regression=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'test_main_execution.py')],
            capture_output=True,env=env,timeout=600)
        (out/'resource.stdout.log').write_bytes(regression.stdout);(out/'resource.stderr.log').write_bytes(regression.stderr)
        count=re.search(rb'Ran (\d+) tests',regression.stderr)
        need(regression.returncode==0 and count is not None and int(count[1])>0 and b'skipped=' not in regression.stderr,
            'main_phase_resource_regressions_failed:'+regression.stderr.decode(errors='replace')[-4000:])
        for name,raw in generated.items():
            need(len(raw)<=1024**2,'main_phase_contract_too_large')
            target=out/'generated'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        bundle=out/'main-phase-source-v1.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:
            for name in sorted(generated):z.writestr(name,generated[name])
        result.update(analysis_complete=True,parsed_python=parsed,metadata_unit_tests=10,actual_declared_cases=260,
            resource_regression_tests=int(count[1]),
            canonical_cases=60,heterogeneous_cases=200,native_declarations_checked=10,
            contracts=[{'workspace_path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in generated.items()],
            bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result))
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','metadata_unit_tests','actual_declared_cases','bundle','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
