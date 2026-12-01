"""Test real sealed pointer roles and P6 refusals, without neural execution."""
from __future__ import annotations
import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--data-output',type=Path,required=True);p.add_argument('--seal-id',required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();data_out=a.data_output.resolve()
    assert out.is_relative_to(CONTROL) and data_out.is_relative_to(DATA/'Experiments') and not out.exists() and not data_out.exists()
    assert a.seal_id.startswith('main-evaluation-lineage-refusal-') and not (DATA/'Seals'/a.seal_id).exists()
    out.mkdir();data_out.mkdir();source=out/'source';source.mkdir()
    state={'kind':'axone_main_evaluation_lineage_tests','schema_version':1,'complete':False,'models_executed':False,
        'native_processes_started':False,'new_main_evaluation_verified':False,'source_root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git=[GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(ROOT)]
        subprocess.run([*git,'fetch','--quiet','--no-recurse-submodules','origin','work/axone_timelearner/28-main-evaluation-lineage'],check=True)
        records=[]
        for name in ('main_evaluation_lineage.py','Analyze-Server15MainEvaluation.py','Seal-Server15Attempt.py','Test-Server15MainEvaluationLineage.py'):
            raw=subprocess.run([*git,'show',a.root_commit+':'+SCRIPTS+name],capture_output=True,check=True).stdout
            ast.parse(raw,filename=name);(source/name).write_bytes(raw)
            records.append({'workspace_path':SCRIPTS+name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        state['source_records']=records
        h=load('tested_main_eval_lineage',source/'main_evaluation_lineage.py')
        api=load('tested_main_eval_reader',source/'Analyze-Server15MainEvaluation.py')
        seal=load('tested_main_eval_sealer',source/'Seal-Server15Attempt.py')
        native=DATA/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        accepted=DATA/'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json'
        failed=DATA/'Seals/main-training-seal-refusal-5341d444-01/pointer.archive.json'
        actual_native=h.verified_pointer(DATA,native,seal,True)
        actual_analysis=h.verified_pointer(DATA,accepted,seal,False)
        assert 'complete' not in actual_analysis['status'] and actual_analysis['status']['analysis_complete'] is True
        state['real_roles_accepted']={'native_manifest_sha256':actual_native['manifest']['sha256'],
            'analysis_manifest_sha256':actual_analysis['manifest']['sha256'],'standard_analysis_has_complete':False}
        try:h.verified_pointer(DATA,failed,seal,False)
        except RuntimeError as error:
            assert str(error)=='main_eval_completed_analysis_required';state['failed_analysis_refused']=True
        else:raise AssertionError('failed analysis admitted')
        common=DATA/'Seals/common-conditions-full-89d084b1-01/pointer.archive.json'
        try:h.native_case(DATA,common,seal,'evaluation')
        except RuntimeError as error:
            assert str(error)=='main_eval_wrong_native_scope';state['other_passed_native_refused']=True
        else:raise AssertionError('unrelated passed gate admitted')
        refusals=[]
        for label,pointer,reason in [('wrong-native',native,'main_eval_wrong_native_scope'),
                                   ('wrong-role',accepted,'main_eval_closed_captured_native_required')]:
            destination=data_out/label
            with redirect_stdout(io.StringIO()):rc=api.analyze(DATA,pointer,seal,destination)
            result=json.loads((destination/'result.json').read_bytes())
            assert rc==1 and result['analysis_complete'] is False and result['native_execution_verified'] is False and result['classification_evaluated'] is False
            assert reason in result['error']
            refusals.append({'input':str(pointer),'output':str(destination),'rejected':True,'reason':reason})
        state['real_wrapper_refusals']=refusals
        attempt=data_out/'wrong-native'
        with redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=DATA,archive_id=h.ARCHIVE,attempt=attempt,
            role='analysis',seal_id=a.seal_id,maximum_bytes=8*1024**2,maximum_files=100))
        archived=DATA/'Seals'/a.seal_id/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=h.ARCHIVE,verify_pointer=archived,
            maximum_bytes=8*1024**2,maximum_files=100))
        pointer=json.loads(archived.read_bytes());assert pointer['status']['analysis_complete'] is False
        state['refusal_sealed_verified']={'pointer':str(archived),'sha256':h.sha(archived.read_bytes()),
            'manifest_sha256':pointer['manifest']['sha256'],'status':pointer['status']}
        state['complete']=True
    except Exception:state['failure']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','real_roles_accepted','failed_analysis_refused','other_passed_native_refused',
        'real_wrapper_refusals','refusal_sealed_verified','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
