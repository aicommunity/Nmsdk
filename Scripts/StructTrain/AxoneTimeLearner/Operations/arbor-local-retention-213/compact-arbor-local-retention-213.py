"""Compact the retained successful source qualification; execute no models."""
import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
base=ctl/'arbor-local-retention-213-source-01'
owner=ctl/'arbor-local-retention-213-owner-01/result.json'
full=base/'result.json';raw=full.read_bytes();value=json.loads(raw);o=json.loads(owner.read_bytes())
assert value['root_commit']=='8e07f5c7692fb4645c58e35391cd9edbc14223a0'
assert value['analysis_complete'] and value['source_files']==2291
assert value['native_cases_declared']==13 and value['foundation_cases_declared']==98
assert not value['cpp_compiled'] and not value['native_tests_executed'] and not value['models_executed']
assert len(value['semantic_mutations_rejected'])==10
job=o['owned_job'];assert o['finished'] and o['complete']
assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
assert job['all_processes_closed'] and not job['descendants_terminated']
result={k:v for k,v in value.items() if k!='source_records'}
result.update(complete_source_record_count=len(value['source_records']),
    full_source_result=dict(path=str(full),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
    owner_result=dict(path=str(owner),bytes=owner.stat().st_size,sha256=hashlib.sha256(owner.read_bytes()).hexdigest()),
    source_owned_job=job,
    source_records=[r for r in value['source_records'] if r['workspace_path'].endswith(('AxoneLocalTraining.cpp','AxoneLocalTraining.h','AxoneArborLocalRetentionChecks.inc','ArborLocalRetentionProtocol-20261205.ru.md'))])
target=base/'compact-result.json';assert not target.exists()
target.write_text(json.dumps(result,indent=2)+'\n')
print('compact_source_result_created')
