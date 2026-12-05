"""Read retained build failure and qualified source; launch no models/builds."""
import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
old=ctl/'arbor-sequence-build-210-owner-01/result.json'
compiler=data/'Builds/build-arbor-sequence-acff4e48-01/build-result.json'
jobpath=data/'Reviews/build-arbor-sequence-acff4e48-01/result.json'
standby=ctl/'arbor-local-retention-213-build-owner-01/result.json'
o,c,j,s=map(read,(old,compiler,jobpath,standby))
assert o['finished'] and not o['complete'] and c['configure_exit']==0
assert [x['exit_code']for x in c['preflight_exits']]==[0,0,1]
assert not c['completed'] and c['build_exit']is None and c['deployment_exit']is None
assert j['all_processes_closed'] and not j['descendants_terminated'] and j['returncode']==1
assert j['execution']=='process_error' and j['validity']=='valid'
assert s['finished'] and not s['complete'] and s['phase']=='waiting_for_actual_prior_build_closure'
assert not (data/'Builds/build-arbor-local-retention-e39e376c-01').exists()
log=data/'Builds/build-arbor-sequence-acff4e48-01/preflight-3.log'
rawlog=log.read_bytes();decoded=rawlog.decode('utf-16' if rawlog.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8',errors='replace')
errors=[line for line in decoded.splitlines() if 'error C'in line]
assert len(errors)==1 and 'error C2679:'in errors[0] and 'AxoneArborManagedSequenceChecks.inc(23)'in errors[0]
out=ctl/'arbor-failure-and-source-214-readback-01';assert not out.exists();out.mkdir()
failure=dict(kind='axone_arbor_sequence_retained_compile_failure',complete=True,
    root_commit='acff4e4800039d55c23d78b4ec59448f867c5920',cpp_objects_compiled=2,test_translation_unit_compiled=False,
    native_checks_executed=False,scientific_models_executed=False,original_failure_preserved=True,
    compiler_errors=errors,owned_job=j,following_source_prepared=True,following_build_started=False,
    evidence=[record(p)for p in (old,compiler,jobpath,standby,log)])
(out/'compile-failure.json').write_text(json.dumps(failure,indent=2)+'\n')
base=ctl/'arbor-local-sequence-214-source-01';full=base/'result.json';v=read(full)
owner=ctl/'arbor-local-sequence-214-owner-01/result.json';q=read(owner);job=q['owned_job']
assert v['analysis_complete'] and v['native_cases_declared']==15 and v['foundation_cases_declared']==113
assert not v['cpp_compiled'] and not v['native_tests_executed'] and not v['models_executed']
assert q['finished'] and q['complete'] and job['execution']=='completed' and job['returncode']==0
assert job['validity']=='valid' and job['all_processes_closed'] and not job['descendants_terminated']
compact={k:value for k,value in v.items()if k!='source_records'}
compact.update(complete_source_record_count=len(v['source_records']),full_source_result=record(full),owner_result=record(owner),
    source_owned_job=job,source_records=[r for r in v['source_records']if r['workspace_path'].endswith(
        ('AxoneArborLocalSequence.cpp','AxoneArborLocalSequence.h','AxoneArborLocalSequenceChecks.inc','ArborLocalSequenceProtocol-20261205.ru.md'))])
(out/'source-compact.json').write_text(json.dumps(compact,indent=2)+'\n')
print(json.dumps(dict(compile_failure_preserved=True,source_files=v['source_files'],native_cases_declared=15,foundation_cases_declared=113)))
