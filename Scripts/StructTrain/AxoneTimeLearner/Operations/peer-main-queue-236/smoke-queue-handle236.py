"""Exercise the queue's real Windows Popen handle API with one non-model child."""
import json,os,socket,subprocess,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\b80d969b')
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times
node=socket.gethostname().upper();tags={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
assert node in tags
out=Path(r'C:\Projects\nmsdk-axone-control')/('peer-main-queue236-handle-smoke-'+tags[node]+'-01');assert not out.exists();out.mkdir()
state=dict(kind='axone_peer_main_queue_actual_handle_smoke',finished=False,complete=False,models_executed=False,execution_node=node)
try:
    api=_Windows()
    with(out/'stdout.log').open('xb')as stdout,(out/'stderr.log').open('xb')as stderr:
        child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time; time.sleep(0.5)'],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        handle=int(child._handle);identity=api.identity(handle);state.update(pid=child.pid,identity=identity)
        assert os.path.samefile(identity['executable'],sys.executable)
        assert child.wait(timeout=30)==0
        times=exited_process_times(api,handle);assert times['creation_filetime']==identity['creation_filetime']
        state.update(complete=True,returncode=child.returncode,process_times=times,scope='one_auxiliary_stdlib_python_child_no_native_model')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;(out/'result.json').write_text(json.dumps(state,indent=2)+'\n');raise SystemExit(0 if state['complete']else 1)
