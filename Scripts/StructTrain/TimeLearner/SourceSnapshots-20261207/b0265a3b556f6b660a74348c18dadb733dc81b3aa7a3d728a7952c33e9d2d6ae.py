from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');old=b/'jobs/windows-branch-measured-count-M4-a3/train/native';new=b/'jobs/windows-branch-count-two-sweeps-g2/train/native';rows=[]
def record(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
for i in range(1,25):
 a=old/('train_stopped_trial_'+str(i)+'.json');c=new/('raw-trial-'+str(i)+'.json');x=json.loads(a.read_bytes());y=json.loads(c.read_bytes());assert x['native_status']==y['native_status']=='completed'and x['observation']['complete']and y['observation']['complete'];p=record(a.with_suffix('.csv'));q=record(c.with_suffix('.csv'))
 rows.append(dict(ordinal=i,source_packet=record(a),observed_packet=record(c),source_csv=p,observed_csv=q,csv_bytes_identical=p['sha256']==q['sha256']and p['bytes']==q['bytes'],model_revision_equal=x['current_base_revision']==y['current_base_revision'],source_trial_id=x['requested_specification']['trial_id'],observed_trial_id=y['requested_specification']['trial_id'],subset_equal=x['requested_specification']['stimulus_subset']==y['requested_specification']['stimulus_subset'],pattern_hash_equal=x['requested_specification']['pattern_hash']==y['requested_specification']['pattern_hash']))
print(json.dumps(dict(kind='timelearner_two_sweep_initial_raw_prefix_readback',schema_version=1,observed_utc=datetime.now(timezone.utc).isoformat(),completed_raw_probe_pairs=24,csv_identical_pairs=sum(r['csv_bytes_identical']for r in rows),model_revision_equal_pairs=sum(r['model_revision_equal']for r in rows),rows=rows,full_new_training_audit_complete=False,originals_unchanged=True,new_model_execution=False,scientific_verdict=None)))
