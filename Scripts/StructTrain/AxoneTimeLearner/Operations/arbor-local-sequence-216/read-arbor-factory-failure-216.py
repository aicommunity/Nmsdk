"""Preserve the actual C2440 syntax failure; no build/model replay."""
import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
base=ctl/'arbor-syntax-215-01';result=base/'result.json';owner=ctl/'arbor-local-sequence-syntax-215-owner-01/result.json'
value=json.loads(result.read_bytes());o=json.loads(owner.read_bytes());job=o['syntax_owned_job']
assert value['finished'] and not value['complete'] and len(value['commands'])==1
assert value['commands'][0]['returncode']!=0 and not value['models_executed'] and not value['full_sdk_compiled']
assert o['finished'] and not o['complete'] and job['all_processes_closed']
stdout=base/'syntax-0.stdout.log';stderr=base/'syntax-0.stderr.log'
lines=(stdout.read_bytes()+stderr.read_bytes()).decode('utf-8',errors='replace').splitlines()
errors=[s for s in lines if 'error C'in s];assert len(errors)==1 and 'error C2440'in errors[0]
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
out=ctl/'arbor-factory-failure-216-readback-01';assert not out.exists();out.mkdir()
summary=dict(kind='axone_arbor_factory_cpp_failure_readback',complete=True,root_commit=value['root_commit'],
    actual_cpp_error=errors,compiler_returncode=value['commands'][0]['returncode'],owned_job=job,
    models_executed=False,native_tests_executed=False,full_sdk_compiled=False,original_failure_preserved=True,
    source_record=value['commands'][0]['source'],context_record=value['context_record'],
    evidence=[record(p)for p in (result,owner,stdout,stderr)])
(out/'result.json').write_text(json.dumps(summary,indent=2)+'\n');print('factory_cpp_failure_preserved')
