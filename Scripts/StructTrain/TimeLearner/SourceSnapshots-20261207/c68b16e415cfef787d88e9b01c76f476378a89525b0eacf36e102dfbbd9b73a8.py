from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize
from Scripts.StructTrain.TimeLearner.linux_frozen_physical_followups import CADENCE_PHASES
script=r'''from pathlib import Path
import sys,json,datetime
B=Path(p['base']);O=B/p['output']/p['job'];sys.path.insert(0,str(B/p['actor']))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
rows=[]
for path in sorted(O.glob('*-result.json')):
 r=json.loads(path.read_bytes());assert r['execution']=='completed'and r['validity']=='valid'
 if p['output']=='readbacks':
  mf=Path(r['native_manifest']['path']);assert file_record(mf)==r['native_manifest'];m=json.loads(mf.read_bytes());assert m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'];N=mf.parent/'native';spec=json.loads((N/'evaluation.json').read_bytes());obs=[json.loads((N/t['observation']).read_bytes())for t in spec['trials']];timing=summarize_trial_timing(spec,obs,m['analysis']['metrics']);evidence=dict(native_manifest=file_record(mf))
 else:
  assert r['all_Native_groups_closed'];audit=Path(r['audit']['path']);assert file_record(audit)==r['audit'];a=json.loads(audit.read_bytes());assert a['frozen_model_verified'];timing=r['timing'];evidence=dict(audit=r['audit'],native_execution=r['native_execution'],process_result=r['process_result'])
 assert len(timing['trials'])==8
 target=next(t for t in timing['trials']if t['label']=='target')
 rows.append(dict(phase=r['phase'],execution=r['execution'],validity=r['validity'],counts=r['counts'],target=target,foil_responses=[t for t in timing['trials']if t['label']=='foil'and t['native_spike_times']],model_revision=r['model_revision'],threshold=r['threshold'],result=file_record(path),evidence=evidence))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=rows,new_Native_calls=0,new_Train=False,new_threshold_selection=False,source_execution_reattested=False)))
'''
tasks=[('M40','17',dict(base='/media/user/Data/TimeLearnerRefactor',output='readbacks',actor='operators/frozen-cadence-ce8ec986e414-20261201',job='classic-rs-tau-cquarter-cadence32-m40-20261201'),'python3'),('Worker4','4',dict(base='/home/user/Nmsdk-experiments',output='readbacks',actor='operators/publication-LT-67050207245b-20261201',job='classic-ns-tau-cquarter-cadence32-worker4-20261201'),'python3'),('Win8','8',dict(base='D:/Projects/TimeLearnerWorker',output='jobs',actor='source-report-cache-timing-4188fa7749db-20261201',job='branch-ns-quarter-cadence32-parallel4-win8-20261201'),'C:/Python313/python.exe -X utf8')]
out=[]
with concurrent.futures.ThreadPoolExecutor(3)as pool:
 fs={pool.submit(remote,n+'-scientific-cadence-current-20261201',ip,'p='+repr(p)+'\n'+script,py=py,timeout=90):n for n,ip,p,py in tasks}
 for f in concurrent.futures.as_completed(fs):
  name=fs[f];v=f.result();v['summary']=summarize([(r['phase'],r)for r in v['cases']],CADENCE_PHASES);out.append(dict(worker=name,readback=v))
  print(json.dumps(dict(worker=name,completed=len(v['cases']),responses=[dict(phase=r['phase'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},target_before_last=r['target']['before_last_input_count'],target_delays=r['target']['spike_times_from_last_input'])for r in v['cases']]),ensure_ascii=False))
dest=T/'TimeLearner-scientific-cadence-three-current-20261201.json';dest.write_text(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=out,full_mode_matrix_complete=False,scientific_verdict=None),ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
