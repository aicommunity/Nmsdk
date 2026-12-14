"""Independent byte/manifest/closed Native readback; never launch a model."""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-read520-source-01'
OUT=D/'Reviews/p8-longwall-readback520-01'
JOB=C/'p8-read520-job-01'
PRIMARY=D/'Reviews/p8-longwall-runtime519-01'
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_read520_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_read520_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_read520_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_longwall_readback520',schema_version=1,actual_parent='p8-longwall-runtime519-01',
        expected_runtime_fingerprint='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
        models_allowed=False,compiler_allowed=False,Native_allowed=False,new_claims_allowed=False,
        scientific_case_execution_admitted=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK))
    entry=C/'p8-runtime519-source-01/prepare-longwall-runtime519.py'
    need(entry.read_bytes()==blob('93428124159385951c5b49d68557686d3fd4cc9c',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-runtime519/prepare-longwall-runtime519.py'),'actual519_source')
    prior=load('P8_read520_actual519',entry);_,policy=prior.declaration()
    return own,p,prior,policy


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        new_claims_created=False,scientific_case_execution_admitted=False,full_P8_accepted=False)
    try:
        own,p,prior,policy=declaration();old,closure,_=prior.basis(policy)
        from Scripts.StructTrain.TimeLearner.runtime import file_record
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        manifest=read(PRIMARY/'runtime.json');verify_runtime(manifest)
        owner=read(PRIMARY/'owner.json');proof=read(PRIMARY/'verification.json')
        need(record(PRIMARY/'verification.json')==dict(bytes=2368,sha256='a8cd82843a93450ba3f34079292d092777e41696891886edfa65e7cda761f4eb') and
            proof['complete'] is True and natural(owner) and owner==read(C/'p8-runtime519-job-01/result.json') and
            owner['process_times']['creation_filetime']=='134413988979000874' and owner['process_times']['exit_filetime']=='134413989644596804',
            'exact_closed519_owner')
        need(record(PRIMARY/'runtime.json')==dict(bytes=16368,sha256='ff1be4cd886b7d9f4dfc6925dde37a65396b7bd7c5db875345565fa0f939fc80') and
            manifest['runtime_fingerprint']==proof['runtime_fingerprint']==p['expected_runtime_fingerprint'] and
            manifest['source_closure']==proof['source_closure']==closure,'exact_new_manifest_and_clean_SDK')
        runtime=PRIMARY/'runtime';expected={Path(old[k]['path']).name for k in ('executable','app_ini')}
        expected.update(Path(r['path']).name for r in old['resolved_libraries']);expected.update(Path(r['path']).name for r in old['runtime_auxiliary_files'].values())
        need({v.name for v in runtime.iterdir()}==expected,'exact_declared_runtime_namespace')
        for key in ('executable','compiler'):need(manifest[key]['sha256']==old[key]['sha256'] and manifest[key]['size']==old[key]['size'],'same_compiled_code')
        need([r['sha256'] for r in manifest['resolved_libraries']]==[r['sha256'] for r in old['resolved_libraries']],'same_DLL_code')
        for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
            need(Path(row['path']).parent==runtime and file_record(Path(row['path']))==row,'actual_copied_runtime_bytes')
        before=Path(old['app_ini']['path']).read_bytes();after=Path(manifest['app_ini']['path']).read_bytes()
        need(before.count(prior.OLD.as_posix().encode())==4 and after==before.replace(prior.OLD.as_posix().encode(),SDK.as_posix().encode()),'only_four_INI_paths_retargeted')
        flags=copy.deepcopy(old['build_flags']);flags.update(role='axon_P8_scientific_longwall_runtime',windows_wall_budget_policy='bounded_7day_v1',
            windows_maximum_wall_seconds='604800',windows_backend_sha256='b526c4ee7fccc3271752bcb7f120a6a78a9a74f4124b09e93992eb4808f9de58',
            SDK_projection_root='fd6950fad4623217ed9661ad6aca8c5d676f0c8e',longwall_qualified_source_root='845b13c13bc3a79a1dd4d4ed7ded8b27484b4875',
            previous_runtime_fingerprint=old['runtime_fingerprint'],runtime_projection_producer_root='93428124159385951c5b49d68557686d3fd4cc9c')
        need(manifest['build_flags']==flags and manifest['windows_backend']==file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'),
            'only_declared_flags_and_actual_new_backend')
        spec=read(PRIMARY/'gate-specification.json');process_root=PRIMARY/'native-gate/process'
        identity,request,closed=[read(process_root/n) for n in ('owned-process.json','request.json','result.json')]
        need(natural(closed) and identity['pid']==7192 and identity['creation_filetime']==closed['process_times']['creation_filetime']=='134413989290686973' and
            closed['process_times']['exit_filetime']=='134413989320397925' and identity['job_name']==request['job_name']==closed['job_name']==
            'Local\\TimeLearner-75648126-b4f7-4938-8902-58e71fcd0034' and closed['cooperative_capture']=='completed' and
            closed['runtime_provenance']=='loaded_files_captured' and identity['suspended_until_limits_applied'] is True,'exact_closed_actual_Native')
        need(request['runtime']==manifest and request['maximum_wall_seconds']==108000 and request['memory_bytes']==512*MIB and
            request['maximum_processes']==4 and spec['schema_version']==7 and spec['expected_test_ids']==[prior.ID] and
            spec['source_root']==str(SDK) and spec['runtime_manifest']==str(PRIMARY/'runtime.json') and spec['artifact_directories']=={} and
            request['arguments']==['--gtest_filter='+prior.ID,'--gtest_output=xml:'+str(PRIMARY/'native-gate/native.xml'),
                '--timelearner-capture-directory',str(process_root)],'exact_pure_gate_arguments_and_long_limits')
        tests=list(ET.parse(PRIMARY/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==prior.ID and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'one_successful_pure_cpp_fixture')
        ready=read(process_root/'capture-ready.json');ack=read(process_root/'capture-ack.json')
        need(ready==dict(kind='native_runtime_capture_ready',schema_version=2,pid=7192,creation_filetime=identity['creation_filetime']) and
            ack==dict(ready,kind='native_runtime_capture_ack'),'kernel_bound_capture_handshake')
        mappings=read(process_root/'loaded-files.json');need(type(mappings) is list and len(mappings)==closed['observed_module_files'],'actual_module_snapshot')
        for row in mappings:need(file_record(Path(row['path']))==row,'actual_observed_module_bytes')
        need(manifest['executable'] in mappings,'actual_executable_mapping')
        protected=read(PRIMARY/'protected-runtime-inputs.json')
        for name,row in protected.items():need(record(name)==row,'unchanged_new_runtime_inputs')
        prior.basis(policy);verify_runtime(manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
            runtime_manifest=ref(PRIMARY/'runtime.json'),closed_actual_Native_independently_read=True,declared_Native_wall_seconds=108000,
            observed_modules=len(mappings),same_executable_DLLs_and_compiler=True,only_four_INI_paths_changed=True,
            explicit_backend_and_flags_verified=True,old_and_new_SDKs_unchanged=True,platform_capability_qualified=True,
            case_resource_and_first_claim_admissions_still_required=True,loaded_files_are_point_in_time_not_lifetime_closure=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_independent_readback');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_read520_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
