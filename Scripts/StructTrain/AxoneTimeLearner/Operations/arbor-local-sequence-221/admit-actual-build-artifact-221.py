"""Admit actual compiler outputs; retain the identified auxiliary cleanup refusal."""
import hashlib,json,os,socket,sys
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
root='1bbf1e8f7d68eeeb8c706ec76a2c1e3f14083cf3';sdk=Path(r'C:\Projects\nmsdk-axone-sdks\1bbf1e8f')
assert socket.gethostname().upper()=='AQUA3060'
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def read(p):return json.loads(p.read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
owner=ctl/'arbor-local-sequence-build-221-owner-03/result.json';o=read(owner);job=o['build_owned_job']
controller=owner.parent/'build-controller/result.json';c=read(controller)
build=data/'Builds/build-arbor-local-sequence-1bbf1e8f-01/build-result.json';b=read(build)
observer=ctl/'arbor-build-auxiliary-221-02/result.json';watch=read(observer)
old_native=ctl/'arbor-local-sequence-native-221-owner-01/result.json';previous=read(old_native)
assert o['finished']and not o['complete']and o['root_commit']==root
assert c['finished']and c['complete']and c['full_sdk_compiled']and not c['models_executed']and c['build_profile_returncode']==0
assert c['source_before']==c['source_after']==source_closure(sdk)
assert b['completed']and b['error']is None and all(b[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
assert len(b['preflight_exits'])==6 and all(r['exit_code']==0 for r in b['preflight_exits'])
assert job['job_name']==r'Local\AxoneWorker-fe02ccf8-489e-459f-b2e0-d25a50f8512b'
assert job['all_processes_closed']and job['validity']=='valid'and job['returncode']==0 and job['execution']=='descendants_remaining'
assert job['descendants_terminated']and job['job_pids_after_main_signal']==job['descendants_at_main_exit']==[13636]
assert watch['finished']and watch['complete']and not watch['processes_stopped']and watch['build_owned_job_result']==job
assert watch['observed_job']['job_name']==job['job_name']and watch['observed_job']['creation_filetime']==job['process_times']['creation_filetime']
rows=[r for r in watch['auxiliaries']if r['pid']==13636];assert len(rows)==1;aux=rows[0]
assert aux['creation_filetime']=='134409566480711260'and aux['executable']==watch['expected_image']['path']
assert aux['job_membership_verified']and aux['query_handle_retained']
assert aux['same_handle_exit_times']['creation_filetime']==aux['creation_filetime']
assert int(aux['same_handle_exit_times']['exit_filetime'])>int(job['process_times']['exit_filetime'])
assert record(watch['expected_image']['path'])==watch['expected_image']
assert previous['finished']and not previous['complete']and previous['models_executed']is False and 'native_owned_job'not in previous
assert previous['phase']=='waiting_for_full_build'and 'full_build_owner_not_accepted_no_native_started'in previous['error']
for path in(data/'NativeChecks/arbor-local-sequence-foundations-1bbf1e8f-01',
    data/'Runtime/1bbf1e8f-arbor-foundations-projection-01',data/'Reviews/arbor-local-sequence-foundations-1bbf1e8f-01'):
    assert not path.exists(),'native_may_already_have_started'
out=ctl/'arbor-build-artifact-221-01';assert not out.exists();out.mkdir()
proof=dict(kind='axone_arbor_independent_compiled_artifact_admission',complete=True,root_commit=root,
    full_sdk_compiled=True,models_executed=False,native_115_still_required=True,build_repeated=False,
    original_failed_owner_preserved=True,original_failed_native_waiter_preserved=True,
    forced_auxiliary_identity=aux,original_build_owned_job=job,
    scope='Actual configure, six object targets, full build and deployment; no promotion of the refused supervisor',
    evidence=[record(p)for p in(owner,controller,build,observer,old_native)])
(out/'result.json').write_text(json.dumps(proof,indent=2)+'\n')
