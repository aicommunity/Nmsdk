from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-balanced-short16-parallel4-jump12-20261201-r2';C=B/'requests'/J;O=B/'readbacks'/J;sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
def proc(pid,start):
 try:
  p=Path('/proc',str(pid));parts=(p/'stat').read_text().rsplit(') ',1)[1].split()
  if parts[19]!=start:return dict(identity_live=False)
  status={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()};return dict(identity_live=parts[0]not in('Z','X'),pid=pid,VmHWM=status.get('VmHWM'),VmRSS=status.get('VmRSS'),state=status['State'])
 except (OSError,ValueError):return dict(identity_live=False)
files={}
for p in [O/'progress.json',O/'failure.json',O/'terminal.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[p.name]=dict(record=file_record(p),value={k:x for k,x in v.items()if k not in ['cases','trials','results','traceback','log']})
owner=json.loads((O/'owner.json').read_bytes());groups=[]
for p in [*O.glob('*/controller/contained'),*O.glob('*/run/process/contained')]:
 if not(p/'owned-unit.json').is_file():continue
 binding=json.loads((p/'owned-unit.json').read_bytes());state=inspect(p);group=Path('/sys/fs/cgroup')/binding['control_group'].lstrip('/')
 groups.append(dict(path=str(p),request=file_record(p/'request.json'),binding=file_record(p/'owned-unit.json'),memory_max=state.get('memory_max'),all_processes_closed=state['all_processes_closed'],proc=proc(binding['initial_main_pid'],binding['initial_start_ticks']),kernel={k:(group/k).read_text().strip()for k in ['memory.current','memory.peak','memory.events','memory.swap.current']if(group/k).is_file()}))
lease=json.loads((O/'reservation.json').read_bytes())if(O/'reservation.json').is_file()else None
declaration=json.loads((O/'declaration.json').read_bytes())if(O/'declaration.json').is_file()else None
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),owner=owner,owner_state=proc(owner['pid'],owner['start_ticks']),files=files,lease_demands=lease['demands']if lease else None,declared_conditions=len(declaration['cases'])if declaration else None,control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),groups=groups)))
'''
v=remote('Jump12-actual-parallel-cohort-r2-20261201','12',s,timeout=60)
print(json.dumps(dict(owner_state=v['owner_state'],files=v['files'],lease_demands=v['lease_demands'],declared_conditions=v['declared_conditions'],live_Native=[dict(pid=x['proc']['pid'],memory_max=x['memory_max'],kernel=x['kernel'])for x in v['groups']if '/run/process/contained'in x['path']and x['proc']['identity_live']]),ensure_ascii=False))
