from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,datetime,hashlib,subprocess
B=Path('/home/user/Nmsdk-experiments');job='classic-ns-balanced-short16-worker4-20261202-r2';C=B/'requests'/job;M=B/'readbacks'/job
p=C/'declared-cases.json';b=p.read_bytes();d=json.loads(b);rq=(C/'request.json').read_bytes()
out={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':job,'declared_cases':{'path':str(p),'size':len(b),'sha256':hashlib.sha256(b).hexdigest()},'request':{'path':str(C/'request.json'),'size':len(rq),'sha256':hashlib.sha256(rq).hexdigest()},'control_HEAD':subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),'case_conditions':{k:v['condition']['condition_fingerprint']for k,v in d['cases'].items()},'source_model_revision':d['source_model_revision'],'threshold':d['threshold'],'concurrency':d['concurrency'],'aggregate_memory_bytes':d['aggregate_memory_bytes']}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
out['progress']=json.loads((M/'progress.json').read_bytes())
out['result_files']=[p.name for p in M.glob('*-result.json')]
print(json.dumps(out))
'''
d=remote('current-declared-Ns16-binding-20261202','4',s,timeout=45)
assert len(d['case_conditions'])==len(set(d['case_conditions'].values()))==16
assert d['request']['sha256']=='ae85832482026c8d92f7eaea585ad2e9c8f322b52c3207acab32357b2e0bb56f'
assert d['source_model_revision']=='1baa1d4a76e6734481612e198ab5f53a46864046463bdc17bbbdaf0289ffcdcb'
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');p=D/'ClassicNsBalancedShort16Declared-20261202.json';v=json.loads(p.read_bytes());v['actual_committed_declaration_readback']=d;p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps({k:v for k,v in d.items() if k!='case_conditions'},ensure_ascii=False))
