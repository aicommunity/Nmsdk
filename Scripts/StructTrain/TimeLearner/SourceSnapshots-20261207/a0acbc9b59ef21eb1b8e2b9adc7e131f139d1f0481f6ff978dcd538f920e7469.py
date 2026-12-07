from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
selection=json.loads((D/'AlgorithmRequirementNativeSelection-20261202.json').read_bytes())
cases={'classic':'NativeTerminalConfiguredEntry.ClassicFixedN0','branch':'NativeTerminalConfiguredEntry.BranchFixedN1'}
groups={top:next(k for k,v in selection['leaves'].items()if case in v['expected_test_ids'])for top,case in cases.items()}
s=r'''from pathlib import Path
import json,base64,hashlib
groups=GROUPS;B=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-algorithm-requirements836-parallel4-20261202');out={}
for top,group in groups.items():
 mode='N0'if top=='classic'else'N1';p=B/group/'gate/native-composite'/('configured9-'+top+'-terminal-fixed4-'+mode+'-completed')/'cold9-job.json'
 if not p.is_file():
  roots=list((B/group/'gate/native-composite').glob('*/cold9-job.json'))
  out[top]={'missing':str(p),'candidates':[str(x)for x in roots]};continue
 b=p.read_bytes();assert len(b)<=8*1024**2
 out[top]={'record':{'path':str(p),'size':len(b),'sha256':hashlib.sha256(b).hexdigest()},'base64':base64.b64encode(b).decode()}
print(json.dumps(out))
'''.replace('GROUPS',repr(groups))
d=remote('L8-closed-cold9-inputs-20261202','12',s,timeout=45)
summary={}
for top,row in d.items():
 if 'base64' not in row:summary[top]=row;continue
 b=base64.b64decode(row.pop('base64'),validate=True);assert hashlib.sha256(b).hexdigest()==row['record']['sha256']
 p=T/('tl-L8-'+top+'-closed-cold9-job-20261202.json');p.write_bytes(b);job=json.loads(b);row['local_path']=str(p)
 summary[top]={'record':row['record'],'keys':list(job),'configuration_keys':list(job['configuration']),'maximum_model_ticks':job['maximum_model_ticks'],'optional_modes':job['optional_modes']}
(T/'tl-L8-closed-cold9-inputs-20261202.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(summary,ensure_ascii=False))
