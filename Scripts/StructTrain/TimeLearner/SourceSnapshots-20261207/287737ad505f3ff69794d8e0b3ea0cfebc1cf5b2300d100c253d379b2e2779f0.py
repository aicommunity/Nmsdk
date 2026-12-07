from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess,datetime,hashlib
B=Path('/home/user/Nmsdk-experiments');j='Jump12-BranchRs-TauH0-Cquarter-candidate24-cold-20261201';C=B/'requests'/j;S=B/'readbacks'/j;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.contained_process import inspect
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={})
for p in [S/'failure.json',S/'train/process-result.json',S/'train/native/execution.json',S/'train/process/contained/result.json',S/'train/process/contained/failure.json',S/'train/process/contained/terminal.json']:
 if p.is_file():
  raw=p.read_bytes();assert len(raw)<2*1024**2;v=json.loads(raw);v={k:x for k,x in v.items()if k not in ['artifacts','loaded_files','source_closure']};out['files'][str(p.relative_to(S))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
out['group']=inspect(S/'train/process/contained');out['native_inventory']=dict(files=sum(p.is_file()for p in (S/'train/native').rglob('*')),logical_bytes=sum(p.stat().st_size for p in (S/'train/native').rglob('*')if p.is_file()),has_final_execution=(S/'train/native/execution.json').is_file(),has_stopped_state=(S/'train/native/train_stopped_state.json').is_file());out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result','-p','ExecMainStatus'],text=True);out['journal']=subprocess.run(['journalctl','--user-unit=timelearner-'+j+'.service','--no-pager','-n','16','-o','short-iso'],capture_output=True,text=True).stdout[-6000:];print(json.dumps(out))
'''
print(json.dumps(remote('Jump12-budget24-terminal-diagnosis-20261201','12',s,timeout=90),indent=2))
