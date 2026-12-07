from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r3';sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
source=O/'independent-reader.json';v=json.loads(source.read_bytes());rows=[]
for r in v['cases']:
 trials=r['timing']['trials'];steps=[b['first_actual_input']-a['first_actual_input']for a,b in zip(trials,trials[1:])]
 rows.append(dict(phase=r['phase'],actual_first_input_spacing_ticks=[round(t*2000)for t in steps],first_actual_input_times=[t['first_actual_input']for t in trials],target_pattern_span_seconds=next(t['last_actual_input']-t['first_actual_input']for t in trials if t['label']=='target')))
N=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/M40-BranchRs-cadence32-Data2-independent-gallery-20261201/restored/cadence/short-r0-reset/run/native');examples=[]
for name in ['trial-0.json','trial-1.json']:
 p=N/name;o=json.loads(p.read_bytes());examples.append(dict(source=file_record(p),keys=list(o),fields={k:o[k]for k in ['onset','begin','end','complete','censored','stimulus_times','frequency_hz']if k in o}))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='timelearner_declared_window_and_actual_cadence_scope',schema_version=1,frequency_hz=2000,source=file_record(source),cases=rows,examples=examples,new_Native_calls=0)))
'''
v=remote('actual-cadence-spacing-proof-20261201','17',s,timeout=60)
local=json.loads((R/'Docs/StructTrain/TimeLearner/BranchRsBalancedShort16Complete-20261201.json').read_bytes());balanced=[]
for r in local['cases']:
 trials=r['trials'];balanced.append(dict(case_id=r['case_id'],actual_first_input_spacing_ticks=[round((b['first_actual_input']-a['first_actual_input'])*2000)for a,b in zip(trials,trials[1:])]))
v['balanced_short16']=dict(source='BranchRsBalancedShort16Complete-20261201.json',cases=balanced)
p=T/'TimeLearner-actual-cadence-spacing-20261201.json';assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
print(json.dumps(dict(phase_types={cadence:sorted({tick for r in v['cases']if r['phase'].startswith(cadence+'-')for tick in r['actual_first_input_spacing_ticks']})for cadence in ['short','long']},balanced_ticks=sorted({tick for r in balanced for tick in r['actual_first_input_spacing_ticks']}),examples=v['examples']),ensure_ascii=False))
