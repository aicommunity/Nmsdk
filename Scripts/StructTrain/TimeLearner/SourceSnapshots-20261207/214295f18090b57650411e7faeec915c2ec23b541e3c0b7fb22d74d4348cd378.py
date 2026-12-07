from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-measured-count-M4-a3/train/native');p=b/'composite-measurements/group-000158.json';v=json.loads(p.read_bytes());out=dict(keys=list(v),fields={})
for k,x in v.items():
 if isinstance(x,dict):out['fields'][k]=list(x)
 elif isinstance(x,list):out['fields'][k]=dict(type='list',length=len(x))
 else:out['fields'][k]=str(x)[:300]
proof=json.loads(Path('C:/Projects/TimeLearnerWorker/jobs/windows-closed-measured-count-primary-audit-i1/tmp/matched-count-training-audit.json').read_bytes());a=proof['full_primary_audit']['training_audit'];out['audit_path']=[]
for _ in range(6):
 out['audit_path'].append(dict(keys=list(a),schema=a.get('package_schema_version')))
 if 'composite_measurements'in a:
  out['last_four_audited_groups']=a['composite_measurements']['groups'][-4:];break
 a=a.get('source_audit',{});
 if not a:break
print(json.dumps(out,allow_nan=False))
