"""Qualify explicit long-wall file guard on actual owned fixture files."""
import ast
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(SDK))
OWN=C/'p8-guard524-source-01'
OUT=D/'Reviews/p8-longwall-output-guard524-01'
JOB=C/'p8-guard524-job-01'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_guard524_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_guard524_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def declaration():
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_guard524_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_longwall_output_guard524',schema_version=1,new_tests=8,actual_file_quota_controls=2,
        original_guard_maximum_wall_seconds=86400,qualified_backend_maximum_wall_seconds=604800,
        models_allowed=False,compiler_allowed=False,Native_allowed=False,new_claims_allowed=False,
        frozen_SDK_mutation_allowed=False,live_controller_mutation_allowed=False,scientific_case_execution_admitted=False,
        full_P8_accepted=False,maximum_output_bytes=64*MIB,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    path=C/'p8-runtime519-source-01/prepare-longwall-runtime519.py'
    need(path.read_bytes()==blob('93428124159385951c5b49d68557686d3fd4cc9c',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-runtime519/prepare-longwall-runtime519.py'),'qualified519_context')
    runtime=load('P8_guard524_runtime519',path);_,policy=runtime.declaration();runtime.basis(policy)
    accepted=D/'Reviews/p8-longwall-readback520-01'
    need(record(accepted/'verification.json')==dict(bytes=1140,sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762') and
        read(accepted/'verification.json')['platform_capability_qualified'] is True and natural(read(accepted/'owner.json')),
        'independent520_platform_qualification')
    original=SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'
    need(original.read_bytes()==blob('686dbaf1267f2844f9eab939038617f0e9f7ae5c',
        'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),'unchanged_frozen_guard_source')
    return own,p,runtime,policy,original


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        new_claims_created=False,scientific_case_execution_admitted=False,full_P8_accepted=False)
    try:
        own,p,runtime,policy,original=declaration();before=record(original);sys.path.insert(0,str(OWN))
        context=dict(runtime_manifest=str(runtime.OUT/'runtime.json'),fixtures=str(OUT/'fixtures'))
        save(OUT/'context.json',context);os.environ['AXONE_P8_GUARD524_CONTEXT']=str(OUT/'context.json')
        module=load('p8_longwall_output_guard',OWN/'p8_longwall_output_guard.py')
        need(Path(sys.modules[module.OutputBudgetGuard.__module__].__file__).resolve()==original,'actual_unchanged_base_guard')
        tests=load('test_p8_longwall_output_guard',OWN/'test_p8_longwall_output_guard.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0),'new_guard_tests')
        cancellations=[]
        for path in (OUT/'fixtures').glob('*/resource-cancel.json'):
            value=read(path);need(value['reason'] in ('primary_output_stop_threshold','log_output_stop_threshold') and
                value['limits']['maximum_wall_seconds']==159600,'actual_unchanged_file_quota_stop')
            cancellations.append(dict(reference=ref(path),reason=value['reason']))
        need(sorted(r['reason'] for r in cancellations)==['log_output_stop_threshold','primary_output_stop_threshold'],'two_actual_file_quota_controls')
        save(OUT/'actual-file-quota-controls.json',dict(complete=True,controls=cancellations,models_executed=False,processes_terminated_by_guard=False))
        runtime.basis(policy);need(record(original)==before,'frozen_guard_unchanged')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_guard=ref(original),
            actual_file_quota_controls=2,qualified_constructor_wall_budgets=[108000,159600,187200,604800],
            inherited_nonwall_validation_and_sampling_preserved=True,frozen_SDKs_unchanged=True,live_controllers_unchanged=True,
            actual_Native_and_case_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_guard_qualification');OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_guard524_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
