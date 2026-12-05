"""Seal actual peer CPP33 after natural closure; do not execute any test."""
import argparse,contextlib,importlib.util,io,json,os,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'qualified-controls229-source-01';out=CTL/'peer-cpp33-232-seal-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
import qualified_axone_runtime as q
spec=importlib.util.spec_from_file_location('peer_cpp33_seal',SOURCE/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
state=dict(kind='axone_actual_peer_cpp33_sealing',finished=False,complete=False,models_executed=False,nodes=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    for node in ('MINIPC','RYZEN7-5825U'):
        label=q.metadata_label('main_peers',node);native=DATA/'NativeChecks'/label;actual=q.read(native/'result.json');job=q.read(native/'native-gate/process/result.json')
        assert actual['complete']and actual['native_checks_passed']and actual['expected_cases']==33 and actual['execution_node']==node and not actual['models_executed']
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        pointer=DATA/'Seals'/label/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):
            seal.seal(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=native,seal_id=label,role='native',maximum_bytes=2*1024**3,maximum_files=2000))
            seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2*1024**3,maximum_files=2000))
        state['nodes'].append(dict(execution_node=node,native_checks_passed=True,expected_cases=33,pointer=dict(archive_relative=pointer.relative_to(DATA).as_posix(),**q.record(pointer))));save()
    state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
