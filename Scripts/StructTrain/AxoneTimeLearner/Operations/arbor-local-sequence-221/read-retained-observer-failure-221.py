"""Read the actual failed full build; execute no compiler or model."""
import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
owner=ctl/'arbor-local-sequence-build-218-owner-02/result.json'
controller=owner.parent/'build-controller/result.json'
evidence=data/'Builds/build-arbor-local-sequence-feb4102c-01'
build=evidence/'build-result.json';log=evidence/'build.log'
o=json.loads(owner.read_bytes());c=json.loads(controller.read_bytes());b=json.loads(build.read_bytes())
assert o['finished'] and not o['complete'] and o['build_owned_job']['all_processes_closed']
assert c['finished'] and not c['complete'] and not c['models_executed']
assert b['configure_exit']==0 and len(b['preflight_exits'])==3
assert all(r['exit_code']==0 for r in b['preflight_exits'])
assert b['build_exit']==1 and b['deployment_exit'] is None and not b['completed']
raw=log.read_bytes();lines=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff'))else'utf-8',errors='replace').splitlines()
errors=[s for s in lines if 'error C'in s]
assert any('AxoneLocalTraining.cpp(132)'in s and 'error C2664'in s for s in errors)
assert any('error C2088'in s for s in errors)
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
out=ctl/'arbor-retained-observer-failure-221-readback-01';assert not out.exists();out.mkdir()
result=dict(kind='axone_retained_receiver_observer_full_build_failure',complete=True,
    root_commit=c['root_commit'],original_failure_preserved=True,actual_cpp_errors=errors,
    configure_exit=0,preflight_exits=b['preflight_exits'],build_exit=1,deployment_exit=None,
    full_sdk_compiled=False,models_executed=False,native_tests_executed=False,
    owned_job=o['build_owned_job'],evidence=[record(p)for p in(owner,controller,build,log)])
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
