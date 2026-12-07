from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])));from tl_remote_api_20261130 import remote
w=r'''from pathlib import Path
import json,hashlib
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-rs-con-actual-recognition-win8-20261201';O=B/'readbacks/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3';rt=json.loads((B/'jobs/classic-rs-capacitance-matched-cold-pair-win8-20261130-r4/native-runtime.json').read_bytes());m=json.loads((O/'figures/manifest.json').read_bytes());rows=[]
for prefix in['continuous-rotation4','reset-rotation4']:
 for response in['TP','FP']:
  r=next(r for r in m['figures']if r['id'].startswith(prefix+'-')and r['response']==response);rows.append({k:r[k]for k in['id','trial_id','sample_id','response','soma_count','relative_stimulus_times','relative_spike_times','files','positive_full_view']})
state={}
for name in ['failure.json','controller-terminal.json','source-admission.json','conversion-closed.json','baseline-closed.json','threshold-proposal.json','confirmation-closed.json','frozen-test-closed.json']:
 p=C/name
 if p.is_file():
  raw=p.read_bytes();v=json.loads(raw);state[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
flags={k:v for k,v in rt.get('build_flags',{}).items()if len(json.dumps(v))<1000};print(json.dumps(dict(gallery_selected_rows=rows,recognition=state,build_flags=flags,build_flag_keys=list(rt.get('build_flags',{})))))
'''
l=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');p=B/'readbacks/Linux-window2-build-agent-20261129/NeuroModelerConsole-runtime.json';v=json.loads(p.read_bytes());flags=v.get('build_flags',{});print(json.dumps(dict(build_flags={k:x for k,x in flags.items()if len(json.dumps(x))<1000},build_flag_keys=list(flags))))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for role,f in [('Win8',pool.submit(remote,'Win8-COn-status-buildflags-and-88-gallery-20261201','8',w,'C:/Python313/python.exe')),('M40',pool.submit(remote,'M40-runtime-buildflags-scientific-cost-readback-20261201','17',l))]:
  try:print(json.dumps(dict(role=role,result=f.result()),indent=2))
  except Exception as e:print(json.dumps(dict(role=role,error=repr(e))))
