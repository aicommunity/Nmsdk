from tl_remote_api_20261130 import *
import collections,concurrent.futures
s=r'''from pathlib import Path
import json,collections
p=PAYLOAD;B=Path(p['base']);rows={}
for name,area in p['jobs']:
 D=B/area/name;r={}
 for fn in ['terminal.json','failure.json','progress.json']:
  if(D/fn).exists():
   v=json.loads((D/fn).read_bytes());r[fn]={k:v[k]for k in ['execution','reason','UTC','completed','completed_cases','case_index','current','running_study','catalogue','recognition_DATA','observations_reaudited']if k in v}
 if(D/'matrix-result.json').is_file():
  a=json.loads((D/'matrix-result.json').read_bytes());r['counts_by_phase']=a['matrix']['counts_by_phase'];r['new_foils']=a['new_foils']['counts'];r['all16_first_trials_preserved']=a['all16_first_trials_preserved']
 if(D/'fourth-history-result.json').is_file():
  a=json.loads((D/'fourth-history-result.json').read_bytes());r['fourth']=[dict(tick=x['tick'],reset_policy=x['reset_policy'],comparable=x['prefix_comparability_verified'],reference_counts=x['reference_counts'],observed_counts=x['observed_counts'],prefix_spikes=x['probe_prefix']['observed_spikes_before_cutoff'])for x in a['cases']]
 rows[name]=r
print(json.dumps(rows))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','python3',[('COn-native-recognition-17-20261130-r2','readbacks'),('COn-same-matrix-recognition-17-20261130','readbacks')]),('12','/home/user/Nmsdk-experiments','python3',[('COn-native-recognition-12-20261130-r2','readbacks'),('COn-same-matrix-recognition-12-20261130','readbacks')]),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',[('classic-nsgen-cap32-win14-33-analysis-primary-20261130','jobs'),('classic-nsgen-fourth-history-win14-20261130','controls')]),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe',[('classic-nsgen-win8-fourth-analysis-primary-20261130','controls'),('classic-nsgen-win8-fourth-analysis-primary-20261130','jobs')]),('4','/home/user/Nmsdk-experiments','python3',[('Win14-NsGen-cap32-33conditions-independent-reader4-20261130','readbacks')])]
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as e:
 fs={e.submit(remote,'scientific-results-current-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,jobs=jobs))),py=py):ip for ip,b,py,jobs in rows}
 for f in concurrent.futures.as_completed(fs):
  try:
   value=f.result();out=value
   if fs[f]=='14':
    v=next(iter(value.values()));c=v.get('counts_by_phase',{});v['groups']={g:dict(collections.Counter(tuple(x[k]for k in ['TP','FP','FN','TN'])for name,x in c.items()if name.startswith('cadence-'+g.split('/')[0])and name.endswith(g.split('/')[1])))for g in []};v['counts_histogram']=str(collections.Counter(tuple(x[k]for k in ['TP','FP','FN','TN'])for x in c.values()));v.pop('counts_by_phase',None)
   print(fs[f],json.dumps(out)[:2400])
  except BaseException as ex:print(fs[f],str(ex))
