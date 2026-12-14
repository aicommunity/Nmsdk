"""Read the actual C2362/C2045 failure without running a compiler or model."""
import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
base=ctl/'arbor-syntax-216-01';result=base/'result.json'
owner=ctl/'arbor-local-sequence-syntax-216-owner-01/result.json'
blocked=ctl/'arbor-local-sequence-build-216-owner-01/result.json'
value=json.loads(result.read_bytes());o=json.loads(owner.read_bytes());job=o['syntax_owned_job']
assert value['root_commit']=='ad5876c10b32531ae40ed6d374b0d17f52c649da'
assert value['finished'] and not value['complete'] and len(value['commands'])==2
assert value['commands'][0]['returncode']==0 and value['commands'][1]['returncode']!=0
assert o['finished'] and not o['complete'] and job['all_processes_closed']
build=json.loads(blocked.read_bytes());assert build['finished'] and not build['complete'] and 'build_owned_job'not in build
assert not Path(r'C:\Projects\nmsdk-axone-builds\ad5876c1-arbor-local-sequence-release-01').exists()
stdout=base/'syntax-1.stdout.log';stderr=base/'syntax-1.stderr.log'
errors=[s for s in(stdout.read_bytes()+stderr.read_bytes()).decode('utf-8',errors='replace').splitlines()if'error C'in s]
assert len(errors)==3 and sum('error C2362'in s for s in errors)==2 and sum('error C2045'in s for s in errors)==1
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
out=ctl/'arbor-gtest-failure-218-readback-01';assert not out.exists();out.mkdir()
summary=dict(kind='axone_arbor_gtest_label_cpp_failure_readback',complete=True,root_commit=value['root_commit'],
    actual_cpp_errors=errors,production_source_syntax_passed=True,test_translation_unit_syntax_passed=False,
    compiler_returncodes=[c['returncode']for c in value['commands']],owned_job=job,
    models_executed=False,native_tests_executed=False,full_sdk_compiled=False,build_started=False,
    original_failure_preserved=True,evidence=[record(p)for p in(result,owner,blocked,stdout,stderr)])
(out/'result.json').write_text(json.dumps(summary,indent=2)+'\n');print('gtest_cpp_failure_preserved')
