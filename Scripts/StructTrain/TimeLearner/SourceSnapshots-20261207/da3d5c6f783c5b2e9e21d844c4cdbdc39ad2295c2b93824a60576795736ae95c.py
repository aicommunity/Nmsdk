from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,collections
p=PAYLOAD;N=Path(p['base'])/('jobs'if p['windows']else'readbacks')/p['job']/'C-On/train/native';summary=N/'train_stopped_summary.json';v=json.loads(summary.read_bytes());h=v.get('historical_summary',v);rows=[]
def cap(c):
 if not isinstance(c,dict):return c
 out={k:x for k,x in c.items()if isinstance(x,(int,float,str,bool,type(None)))and len(str(x))<140}
 for key,x in c.items():
  if isinstance(x,dict):out[key]=dict(entries=len(x),unique_values=sorted(set(x.values()))if all(isinstance(z,(int,float))for z in x.values())else None)
 return out
for c in h.get('candidates',[]):rows.append(dict(input=c['input_index'],L=c['parameters']['length'],Rs=c['parameters']['resistance'],Ns=c['parameters']['synapses'],purpose=c['measurement_purpose'],timing=[c['timing_low'],c['timing_high']],amplitude=c['amplitude_residual'],within=[c['within_timing'],c['within_amplitude']],capacitance=cap(c.get('capacitance'))))
out=dict(summary_bytes=summary.stat().st_size,summary_keys=list(v),history_keys=list(h),status=v.get('status'),reason=v.get('reason'),parameters=v.get('parameters'),small_history={k:x for k,x in h.items()if isinstance(x,(int,float,str,bool,type(None)))},candidates=rows,capacitance=cap(v.get('capacitance')),reference_count=len(h.get('references',[])))
print(json.dumps(out))
'''
rows=[('8','D:/Projects/TimeLearnerWorker','classic-rs-capacitance-matched-cold-pair-win8-20261130-r4',True,'C:/Python313/python.exe'),('12','/home/user/Nmsdk-experiments','branch-rs-capacitance-matched-cold-pair-jump12-20261130',False,'python3')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,'Rs-C-On-closed-summary-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,windows=w))),py=py):ip for ip,b,j,w,py in rows}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();print(fs[f],json.dumps({k:x for k,x in v.items()if k!='candidates'}));print(fs[f]+' candidate distribution',json.dumps(dict(candidates=len(v['candidates']),exploration=[x for x in v['candidates']if x['purpose']=='exploration']))[:7500])
  except Exception as e:print(fs[f],repr(e))
