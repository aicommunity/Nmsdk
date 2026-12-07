from pathlib import Path
import json,hashlib,datetime
c=Path('C:/Projects/TimeLearnerWorker/controls/classic-policy4-primary-audit-dj4');p=c/'restored/science/train/native/train_stopped_summary.json';raw=p.read_bytes();assert len(raw)==53849459 and hashlib.sha256(raw).hexdigest()=='a7452b340ec214ceefd34731b2089322859afe1cdfbf8223e4438104d7103732';d=json.loads(raw);r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_file_sha256=hashlib.sha256(raw).hexdigest(),keys=list(d),fields={},list_sizes={},dictionary_keys={},full_primary_audit_not_inferred=True)
for k,v in d.items():
 if v is None or type(v)in(str,int,float,bool):r['fields'][k]=v
 elif type(v)is list:
  r['list_sizes'][k]=len(v)
  if k=='actual_parameters':r['fields'][k]=v
 elif type(v)is dict:r['dictionary_keys'][k]=list(v)
print(json.dumps(r))