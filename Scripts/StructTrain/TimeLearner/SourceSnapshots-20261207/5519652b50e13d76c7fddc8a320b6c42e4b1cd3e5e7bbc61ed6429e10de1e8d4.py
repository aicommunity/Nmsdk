from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scopes={})
for rel,taskname in [('controls/classic-policy4-recognition-baseline-dj10','TimeLearner-Classic-policy4-recognition-baseline-dj10'),('controls/physical-threshold-proposal-dk8','TimeLearner-Physical-threshold-proposal-dk8'),('controls/classic-policy4-actual-threshold-dk10','TimeLearner-Classic-policy4-actual-threshold-dk10'),('controls/classic-policy4-heldout-dk19','TimeLearner-Classic-policy4-heldout-dk19'),('controls/scorer-negative-actual-profiles-dl5','TimeLearner-Scorer-negative-actual-profiles-dl5'),('controls/scorer-duration-corrected-dl11','TimeLearner-Scorer-duration-corrected-dl11'),('jobs/native-four-owner-profiles-dl5',None),('jobs/classic-policy4-data3-matched-duration-heldout-dk19',None),('jobs/classic-policy4-data2-baseline8-dj10',None),('jobs/classic-policy4-data3-midgap-dk10',None),('jobs/classic-policy4-data3-midgap-eight-dk10',None)]:
 c=b/rel;row=dict(files={},owners=[],observations=len(list((c/'native').glob('trial-*.json'))))
 if taskname:row['task']=task(taskname)
 for n in ('owner.json','supervisor-owner.json','terminal.json','exception.json','supervisor-exception.json','unit-checks.json','process-result.json','proposal.json','waiting.json','source-ready.json','native-ready.json','metadata-terminal.json','metadata-exception.json','metadata-process-result.json'):
  p=c/n
  if p.is_file():
   value=json.loads(p.read_bytes());row['files'][n]=value
   if n in ('owner.json','supervisor-owner.json'):row[n+'_live']=live(api,k,value)
 for p in c.rglob('owned-process.json'):
  value=json.loads(p.read_bytes());row['owners'].append(dict(owner=value,live=live(api,k,value)))
 r['scopes'][rel]=row
print(json.dumps(r))
