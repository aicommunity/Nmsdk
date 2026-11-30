"""Check the real refusal-result/sealer interface; never execute a model."""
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
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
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
    out=a.output.resolve();attempt=a.data_output.resolve()
    assert out.is_relative_to(CONTROL) and attempt.is_relative_to(DATA/'Experiments') and not out.exists() and not attempt.exists()
    assert a.seal_id.startswith('main-training-seal-refusal-') and not (DATA/'Seals'/a.seal_id).exists()
    out.mkdir();source=out/'source';source.mkdir()
    state={'kind':'axone_main_training_seal_interface_test','schema_version':1,'complete':False,
        'models_executed':False,'native_processes_started':False,'new_main_training_verified':False,
        'source_root_commit':a.root_commit,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git=[GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(ROOT)]
        subprocess.run([*git,'fetch','--quiet','--no-recurse-submodules','origin','work/axone_timelearner/27-main-training-seal'],check=True)
        records=[]
        for name in ('Analyze-Server15MainTraining.py','Seal-Server15Attempt.py','Test-Server15MainTrainingSeal.py'):
            raw=subprocess.run([*git,'show',a.root_commit+':'+SCRIPTS+name],capture_output=True,check=True).stdout
            ast.parse(raw,filename=name);(source/name).write_bytes(raw)
            records.append({'workspace_path':SCRIPTS+name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        state['source_records']=records
        reader=load('main_training_sealable_reader',source/'Analyze-Server15MainTraining.py')
        seal=load('main_training_standard_sealer',source/'Seal-Server15Attempt.py')
        pointer=DATA/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        # This is a real closed passed gate, but not a main one-condition gate.
        with redirect_stdout(io.StringIO()):rc=reader.analyze(DATA,pointer,ARCHIVE,seal,attempt)
        result_path=attempt/'result.json';result=json.loads(result_path.read_bytes())
        assert rc==1 and result['kind']=='axone_main_training_analysis' and result['analysis_complete'] is False
        assert result['native_execution_verified'] is False and result['classification_evaluated'] is False
        assert 'main_training_wrong_gate_scope' in result['error'] and not (attempt/'analysis.json').exists()
        state['real_wrong_gate_refused_with_canonical_result']=True
        terminal=seal.terminal(attempt,'analysis')
        assert terminal['role']=='analysis' and terminal['analysis_complete'] is False and 'complete' not in terminal
        args=argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,attempt=attempt,role='analysis',seal_id=a.seal_id,
            maximum_bytes=8*1024**2,maximum_files=100)
        with redirect_stdout(io.StringIO()):seal.seal(args)
        archived=DATA/'Seals'/a.seal_id/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=archived,
            maximum_bytes=8*1024**2,maximum_files=100))
        actual=json.loads(archived.read_bytes())
        assert actual['status']==terminal and actual['status']['analysis_complete'] is False and 'native_checks_passed' not in actual['status']
        state['failed_analysis_sealed_and_verified']=True
        state['refusal_archive']={'pointer':str(archived),'sha256':hashlib.sha256(archived.read_bytes()).hexdigest(),
            'manifest_sha256':actual['manifest']['sha256'],'status':terminal,'file_count':actual['file_count'],'total_bytes':actual['total_bytes']}
        accepted=DATA/'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json'
        with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=accepted,
            maximum_bytes=8*1024**3,maximum_files=20000))
        accepted_value=json.loads(accepted.read_bytes());status=accepted_value['status']
        assert status['role']=='analysis' and status['analysis_complete'] is True and 'complete' not in status
        state['accepted_standard_analysis_schema']={'pointer':str(accepted),'pointer_sha256':hashlib.sha256(accepted.read_bytes()).hexdigest(),
            'manifest_sha256':accepted_value['manifest']['sha256'],'status':status,'has_complete_field':False}
        state['assertion_groups_passed']=3;state['complete']=True
    except Exception:state['failure']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','assertion_groups_passed','refusal_archive','accepted_standard_analysis_schema','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
