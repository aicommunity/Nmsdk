from pathlib import Path
import os, sys, json, ast, hashlib, subprocess, concurrent.futures, importlib.util
sys.dont_write_bytecode = True
T = Path(os.environ['TEMP']).resolve(); sys.path.insert(0, str(T))
from tl_remote_api_20261130 import remote, control_dispatch, pack_controls

def native12():
    D = T/'jump12-h1-native12-reader4-20261203-r1-controls'
    q = json.loads((D/'request.json').read_bytes())
    ast.parse((D/'worker.py').read_text('utf8'), feature_version=(3,10))
    assert hashlib.sha256((D/'worker.py').read_bytes()).hexdigest() == q['worker_sha256']
    r = control_dispatch('12', q['home_root'], q['job_id'], D, memory=1024**3, wall=2300)
    (T/'tl-accepted-order-native12-dispatch-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
    return {'native12_dispatch':r}

def windows14():
    D = T/'Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1-controls'
    q = json.loads((D/'request.json').read_bytes())
    q['prior_archive_complete'] = 'win14-inhibition-segei-complete-primary-20261203-r1'
    q['prior_archive_catalogue_sha256'] = '87407c64426b29baa4aa53711592338047c43f00c7fb912943397bcdc8104ec5'
    (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
    s = r'''from pathlib import Path
import sys,json,hashlib,ctypes,subprocess
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');j='Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1'
assert not (B/'controls'/j).exists() and not (B/'jobs'/j).exists()
A=B/'source-inhibition-science-a95ea782c641-20261203';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();P=B/'controls/win14-inhibition-segei-complete-primary-20261203-r1'
terminal=json.loads((B/'jobs/win14-inhibition-segei-complete-primary-20261203-r1/terminal.json').read_bytes());assert terminal['execution']=='completed' and terminal['validity']=='valid'
assert terminal['catalogue']['sha256']=='87407c64426b29baa4aa53711592338047c43f00c7fb912943397bcdc8104ec5' and terminal['catalogue']['size']==18448
owners=[]
for path in [B/'jobs/win14-inhibition-segei-complete-primary-20261203-r1/owner.json',B/'controls/win14-inhibition-branchns-segei-recognition-20261203-r1/owner.json']:
 o=json.loads(path.read_bytes());assert not live(api,k,o),'previous owned controller still live';owners.append(str(path))
m=api.Memory();m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)));assert m.available_physical>=14*1024**3
print(json.dumps(dict(archive_closed=True,available_physical=m.available_physical,checked_owners=owners,catalogue=terminal['catalogue'])))
'''
    before=remote('accepted-order-win14-preflight','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')
    spec=importlib.util.spec_from_file_location('next_inhibition',T/'tl-next-inhibition-evaluations-20261203.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    payload=pack_controls(D,'Declare next finite Branch Ns PSI Both case after closed SegEI archive')
    payload.update(base=q['base'],job_id=q['job_id'])
    # This Train control is final rather than the recognition bootstrap's -prepare directory.
    script=module.dispatch.replace("C=B/'controls'/(p['job_id']+'-prepare')", "C=B/'controls'/p['job_id']")
    assert script != module.dispatch
    result=remote('accepted-order-win14-dispatch','14',script.replace('PAYLOAD',repr(payload)),
                  py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')
    record=dict(preflight=before,dispatch=result,request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest())
    (T/'tl-accepted-order-win14-dispatch-20261203.json').write_text(json.dumps(record,indent=2)+'\n','utf8')
    return {'win14_dispatch':record}

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for f in concurrent.futures.as_completed([ex.submit(native12),ex.submit(windows14)]):
            try: print(json.dumps(f.result()),flush=True)
            except BaseException as e: print(json.dumps({'error':repr(e)}),flush=True)
