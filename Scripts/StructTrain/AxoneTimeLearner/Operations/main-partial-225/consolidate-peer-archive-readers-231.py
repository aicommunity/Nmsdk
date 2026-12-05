"""Reverify peer read evidence against the actual authoritative E: archive."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
out=CTL/'peer-shared231-authority-acceptance-01';assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
spec=importlib.util.spec_from_file_location('peer_archive_authority_format',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
state=dict(kind='axone_peer_shared_archive_authority_acceptance',finished=False,complete=False,models_executed=False,nodes=[])
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    for tag,node in (('n08','MINIPC'),('n14','RYZEN7-5825U')):
        folder=CTL/('peer-shared231-'+tag);owner=read(folder/'owner.json');actual=read(folder/'reading.json');job=read(folder/'owned-job.json')
        assert owner['finished']and owner['complete']and not owner['models_executed']and owner['execution_node']==node and owner['reader_owned_job']==job
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        assert actual['complete']and not actual['models_executed']and actual['archive_drive']['released']is True and len(actual['pointers'])==3
        for r in actual['pointers']:
            path=DATA/r['archive_relative'];rec=record(path);assert all(rec[k]==r[k]for k in('bytes','sha256'))
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,maximum_bytes=4*1024**3,maximum_files=20000))
        state['nodes'].append(dict(execution_node=node,real_pointers_verified=3,owner=record(folder/'owner.json'),reading=record(folder/'reading.json'),closed_owned_job=record(folder/'owned-job.json')));save()
    assert source_closure(SDK)==before
    state.update(complete=True,verified_real_pointers=6,compiled_source_unchanged=True,scientific_execution_authorized=False,
        old_0af_admission_transferred_to_b80=False,scope='Actual shared-volume read-only verifier, not qualification of new model execution')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
