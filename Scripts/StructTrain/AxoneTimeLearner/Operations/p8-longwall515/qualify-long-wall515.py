"""Qualify bounded opt-in Windows wall policy, using owned Python fixtures.

No models, compiler, Native GTest or scientific first claim. Existing frozen
backend remains unchanged; a separate scientific SDK/runtime is still needed.
"""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-longwall515-source-01'
OUT=D/'Reviews/p8-long-wall515-backend-01'
JOB=C/'p8-longwall515-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_longwall515_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_longwall515_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_bounded_longwall515_qualification',schema_version=1,new_tests=9,actual_Python_children=4,
        accepted_long_wall_budgets=[108000,187200,604800],default_wall_cap=86400,optin_wall_cap=604800,
        original_backend=dict(bytes=26001,sha256='27bc6dfa1772a1b5fc9a162b873719d687644f183e258ce6b6c3f0fabecc3137'),
        models_allowed=False,compiler_allowed=False,Native_GTest_allowed=False,scientific_claims_allowed=False,
        existing_frozen_backend_mutation_allowed=False,scientific_runtime_admitted=False,full_P8_accepted=False,
        maximum_output_bytes=64*MIB,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),
        'published_scope')
    return own,p


def core_equivalence(policy):
    old=SDK/'Scripts/StructTrain/TimeLearner/windows_process.py';need(record(old)==policy['original_backend'],'exact_original_frozen_backend')
    raw=(OWN/'windows_process.py').read_bytes();start=b'# BEGIN explicit_bounded_long_wall_v1\n';end=b'# END explicit_bounded_long_wall_v1\n\n\n'
    need(raw.count(start)==raw.count(end)==1,'one_explicit_feature_region');begin=raw.index(start);stop=raw.index(end)+len(end)
    reverted=raw[:begin]+raw[stop:]
    new=b'.1 <= maximum_wall_seconds <= wall_budget_limit(manifest),';previous=b'.1 <= maximum_wall_seconds <= 86400,'
    need(reverted.count(new)==1,'one_wall_predicate_change');reverted=reverted.replace(new,previous)
    need(reverted==old.read_bytes(),'all_other_backend_bytes_unchanged')
    value=dict(complete=True,kind='axone_p8_longwall_backend_core_source_equivalence',schema_version=1,original=ref(old),
        qualified_source=ref(OWN/'windows_process.py'),only_explicit_optin_wall_policy_changed=True,
        process_memory_caps_kernel_identity_capture_cleanup_source_unchanged=True,original_frozen_backend_modified=False,
        old_scientific_suites_reexecuted=False,scientific_runtime_admitted=False)
    save(OUT/'core-equivalence.json',value);return value


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_GTest_executed=False,
        scientific_claims_created=False,scientific_runtime_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration();sys.path.insert(0,str(SDK));equivalence=core_equivalence(p)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(SDK)
        backend=load('Scripts.StructTrain.TimeLearner.windows_long515',OWN/'windows_process.py')
        tests=load('P8_longwall515_new_tests',OWN/'test_windows_long_wall_backend.py')
        tests.BACKEND=backend;tests.SOURCE=SDK;tests.OUTPUT=OUT/'fixtures';log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=9,failures=0,errors=0,skipped=0),'new_behavior_tests')
        actors=[]
        for path in sorted((OUT/'fixtures').glob('*/owned-process.json')):
            own_actor=read(path);closed=read(path.parent/'result.json');request=read(path.parent/'request.json')
            need(closed['all_processes_closed'] is True and closed['validity']=='valid' and
                closed['process_times']['creation_filetime']==own_actor['creation_filetime'] and
                own_actor['job_name']==request['job_name']==closed['job_name'],'actual_closed_fixture_actor')
            actors.append(dict(name=path.parent.name,owned_process=ref(path),closed_result=ref(path.parent/'result.json'),
                declared_wall_seconds=request['maximum_wall_seconds'],execution=closed['execution'],models_executed=False))
        need(len(actors)==4 and sorted(a['execution'] for a in actors)==['cancelled','completed','completed','timeout'],'exact_four_new_owned_children')
        save(OUT/'actual-fixture-actors.json',dict(complete=True,actors=actors,scientific_model_processes=0))
        need(source_closure(SDK)==before and record(equivalence['original']['path'])==p['original_backend'],'original_SDK_and_backend_unchanged')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'bounded_output')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_Python_children=4,
            new_backend=ref(OWN/'windows_process.py'),default24h_preserved=True,optin7day_bounded=True,
            normal_completion_and_actual_cancel_timeout_qualified=True,original_backend_unchanged=True,
            future_separate_frozen_SDK_and_Native_runtime_admission_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_backend_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_longwall515_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
