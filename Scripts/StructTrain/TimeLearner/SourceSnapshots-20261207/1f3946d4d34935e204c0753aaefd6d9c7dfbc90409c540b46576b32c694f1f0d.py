from pathlib import Path
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker')
 audit=b/'controls/windows-closed-count-primary-audit-a2'
 source=b/'controls/windows-branch-count-m4-a3'
 template=b/'controls/windows-prepared-long-model-threshold-a2'
 d=json.loads((source/'specification.json').read_bytes());t=json.loads((template/'specification.json').read_bytes())
 donor=Path(t['inputs'])/'native-job-source.json';e=json.loads(donor.read_bytes())
 a=json.loads((audit/'source-audit.json').read_bytes());p=json.loads((b/'jobs/windows-closed-count-primary-audit-a2/tmp/matched-count-training-audit.json').read_bytes())
 print(json.dumps(dict(source_spec_keys=list(d),sdk_source=d.get('sdk_source'),source_runtime=str(source/'runtime.json'),source_audit=a,source_proof_keys=list(p),source_proof_model=p.get('full_primary_audit',{}).get('training_outcome'),donor=str(donor),donor_job_keys=list(e['job']),donor_trials=e['job']['trials'],donor_criterion=e['job']['criterion'],free_bytes=__import__('shutil').disk_usage(b).free,terminal=json.loads((audit/'terminal.json').read_bytes()))))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
