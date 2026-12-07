from pathlib import Path
import datetime,json,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-repeat-win-ea9'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 api,k=_kernel();r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),controls={},jobs={})
 for name in ['Classic-cap8-resume-midgap-confirmation-ej13']:
  p=b/'controls'/name;row=dict(exists=p.exists(),files={})
  for n in ['owner.json','exception.json','terminal.json','threshold-proposal.json','actual-baseline-reuse-audit.json']:
   if(p/n).is_file():
    v=json.loads((p/n).read_bytes());row['files'][n]=v if n!='actual-baseline-reuse-audit.json'else dict(record=file_record(p/n),actual_job_digest_verified=v['actual_job_digest_verified'],baseline_native_not_repeated=v['baseline_native_not_repeated'])
  if(p/'owner.json').is_file():row['owner_live']=live(api,k,json.loads((p/'owner.json').read_bytes()))
  r['controls'][name]=row
 for name in ['classic-cap8-data3-midgap-ej13','classic-cap8-data3-confirmation8-ej13']:
  p=b/'jobs'/name;row=dict(exists=p.exists(),files={},owners=[],trials=[])
  for n in ['terminal.json','exception.json','process-result.json']:
   if(p/n).is_file():row['files'][n]=json.loads((p/n).read_bytes())
  for f in(p/'process').rglob('owned-process.json'):
   v=json.loads(f.read_bytes());row['owners'].append(dict(owner=v,live=live(api,k,v)))
  for f in sorted((p/'native').glob('trial-*.json')):row['trials'].append(f.name)
  r['jobs'][name]=row
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
