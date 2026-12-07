import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,csv,math,sys
from pathlib import Path
sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
W=Path('/home/user/TimeLearnerCadenceOutputs/M40-legacy-growth-routing-original-reproduction-20261204-r2/regression/native/legacy-growth-routing');out={}
for mode in ['Ns','Rs']:
 p=W/mode/'trace.csv';rows=0;positive=0;onsets=[];last=None;previous_source=0.;maximum_dt_error=0.;maximum_soma=0.
 with p.open(newline='')as f:
  reader=csv.DictReader(f);assert reader.fieldnames==['model_time','source_output','listener_input','foreign_output','soma1','soma2','soma3','soma4']
  for record in reader:
   v={k:float(n)for k,n in record.items()};assert all(math.isfinite(x)for x in v.values())
   assert v['listener_input']==v['source_output'] and v['foreign_output']==0.
   t=v['model_time']
   if last is not None:assert t>last;maximum_dt_error=max(maximum_dt_error,abs(t-last-.0005))
   if v['source_output']>0.:
    positive+=1
    if previous_source<=0.:onsets.append(t)
   maximum_soma=max(maximum_soma,max(v['soma'+str(i)]for i in range(1,5)))
   last=t;previous_source=v['source_output'];rows+=1
 assert rows==17408 and last==8.704 and positive>0 and maximum_soma>0. and maximum_dt_error<1e-12
 out[mode]=dict(record=file_record(p),samples=rows,last_model_time=last,positive_stimulus_samples=positive,stimulus_onsets=onsets,maximum_dt_error=maximum_dt_error,listener_equal_to_stimulus_for_all_samples=True,foreign_source_zero_for_all_samples=True,finite_soma_for_all_samples=True,maximum_soma=maximum_soma)
print(json.dumps(out))
'''
r=remote('legacy-growth-R2-trace-reader-20261204','17',s,timeout=45);(T/'tl-legacy-growth-R2-trace-reader-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');p=D/'LegacyClassicGrowthRoutingOriginalProof-20261204.json';d=json.loads(p.read_bytes());d['real_trace_verification']=r;p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:{n:v[n]for n in ['samples','positive_stimulus_samples','last_model_time','maximum_dt_error','maximum_soma']}for k,v in r.items()}))
