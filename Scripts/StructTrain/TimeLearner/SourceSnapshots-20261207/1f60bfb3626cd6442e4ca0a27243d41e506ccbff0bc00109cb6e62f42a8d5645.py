from pathlib import Path
import datetime,json,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-repeat-win-ea9'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 api,k=_kernel();r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),phases={})
 for name in ['classic-cap8-native-recognition-conversion-dz21','classic-cap8-data2-baseline8-ea4','classic-cap8-data3-midgap-ea4','classic-cap8-data3-confirmation8-ea4','classic-cap8-fresh-physical-repeat-ea13']:
  out=b/'jobs'/name;row=dict(exists=out.exists(),files={},owners=[],trial_files=[])
  for n in ['terminal.json','process-result.json','exception.json']:
   if(out/n).is_file():row['files'][n]=json.loads((out/n).read_bytes())
  for f in(out/'process').rglob('owned-process.json'):
   v=json.loads(f.read_bytes());row['owners'].append(dict(owner=v,live=live(api,k,v)))
  for f in sorted((out/'native').glob('trial-*.json')):row['trial_files'].append(dict(name=f.name,bytes=f.stat().st_size,mtime=datetime.datetime.fromtimestamp(f.stat().st_mtime,datetime.timezone.utc).isoformat()))
  r['phases'][name]=row
 c=b/'controls/Classic-cap8-baseline-midgap-confirmation-ea4'
 for n in ['threshold-proposal.json','terminal.json','exception.json']:
  if(c/n).is_file():r[n]=json.loads((c/n).read_bytes())
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
