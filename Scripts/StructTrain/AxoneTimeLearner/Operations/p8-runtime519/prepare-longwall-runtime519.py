"""Copy qualified binaries to an independent long-wall runtime, no codegen.

One pure C++ decoder smoke checks the actual Native gate with a >24h declared
budget. It is an interoperability fixture, not Train/Cal/Test or model execution.
"""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OLD=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-runtime519-source-01'
OUT=D/'Reviews/p8-longwall-runtime519-01'
JOB=C/'p8-runtime519-job-01'
BASE=D/'Reviews/p8-cal-runtime508-artifact-01'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_runtime519_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_runtime519_qualified515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_runtime519_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_longwall_runtime519',schema_version=1,SDK_projection_root='fd6950fad4623217ed9661ad6aca8c5d676f0c8e',
        baseline_runtime_fingerprint='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610',
        smoke_test_id=ID,smoke_declared_native_wall_seconds=108000,smoke_outer_wall_seconds=1800,
        compiler_allowed=False,models_allowed=False,training_allowed=False,calibration_allowed=False,independent_Test_allowed=False,
        Native_pure_decoder_smoke_allowed=True,scientific_execution_admitted=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)), 'published_scope')
    # Select the new package before any old metadata helper can cache its backend.
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.TimeLearner import windows_process,native_gate
    need(Path(windows_process.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py').resolve() and
        Path(native_gate.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/native_gate.py').resolve(),'actual_new_gate_and_backend_modules')
    return own,p


def basis(policy):
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    path=D/'Reviews/p8-clean-sdk518-01/verification.json';proof=read(path);owner=read(path.parent/'owner.json')
    need(record(path)==dict(bytes=714,sha256='a594e820d12faf4ea95fff334c6e15fc2ee6a2ad589528968d0a5cc7dd0e3ff8') and
        proof['complete'] is True and proof['projection_root']==policy['SDK_projection_root'] and proof['repository_count']==8 and
        natural(owner) and owner==read(C/'p8-sdk518-job-01/result.json') and owner['process_times']['creation_filetime']=='134413978176516824' and
        owner['process_times']['exit_filetime']=='134413978356342199','actual_clean518_projection')
    path=BASE/'verification.json';old=read(path);owner=read(BASE/'owner.json')
    need(record(path)==dict(bytes=1989,sha256='83d0fe0e389576f1e8ff493a2cbfdd90bdada7ae2980dc845e1f819f48686017') and
        old['complete'] is True and old['runtime_fingerprint']==policy['baseline_runtime_fingerprint'] and natural(owner) and
        owner==read(C/'p8-artifact508-job-01/result.json'),'accepted508_code_basis')
    manifest=read(BASE/'runtime.json');verify_runtime(manifest)
    protected=read(old['protected_inputs']['path'])
    need(record(old['protected_inputs']['path'])=={k:old['protected_inputs'][k] for k in ('bytes','sha256')},'exact508_protected_index')
    for path,row in protected.items():need(record(path)==row,'unchanged508_compiled_source_objects_assets')
    closure=source_closure(SDK);original=source_closure(OLD)
    need(original==manifest['source_closure'] and len(closure)==8 and closure['root']['head']==policy['SDK_projection_root'] and
        all(closure[k]==v for k,v in original.items() if k!='root'),'same_seven_submodule_basis_and_original_SDK')
    return manifest,closure,protected


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Train_executed=False,Cal_executed=False,
        independent_Test_executed=False,scientific_execution_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration();old,closure,protected=basis(p)
        from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
        old_dir=Path(old['executable']['path']).parent;runtime=OUT/'runtime';runtime.mkdir(exist_ok=False)
        files=list(old_dir.iterdir());need(len(files)<=64 and all(v.is_file() for v in files),'bounded_flat_old_runtime')
        assets={v.name:record(v) for v in files}
        for path in files:
            shutil.copyfile(path,runtime/path.name);need(record(runtime/path.name)==assets[path.name],'exact_asset_copy')
        ini=runtime/Path(old['app_ini']['path']).name;original=ini.read_bytes()
        old_prefix=OLD.as_posix().encode();new_prefix=SDK.as_posix().encode()
        need(original.count(old_prefix)==4 and b'AutoStartProjectFlag=0' in original and b'AutostartServer=0' in original,'only_declared_INI_source_paths')
        ini.write_bytes(original.replace(old_prefix,new_prefix));need(ini.read_bytes().replace(new_prefix,old_prefix)==original,'INI_path_only_retargeting')
        manifest=copy.deepcopy(old);manifest.update(source_closure=closure,windows_source_root=str(SDK),
            executable=file_record(runtime/Path(old['executable']['path']).name),app_ini=file_record(ini),
            resolved_libraries=[file_record(runtime/Path(r['path']).name) for r in old['resolved_libraries']],
            windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'),
            runtime_auxiliary_files={k:file_record(runtime/Path(r['path']).name) for k,r in old['runtime_auxiliary_files'].items()})
        flags=manifest['build_flags'];flags.update(role='axon_P8_scientific_longwall_runtime',windows_wall_budget_policy='bounded_7day_v1',
            windows_maximum_wall_seconds='604800',windows_backend_sha256=manifest['windows_backend']['sha256'],
            SDK_projection_root=p['SDK_projection_root'],longwall_qualified_source_root='845b13c13bc3a79a1dd4d4ed7ded8b27484b4875',
            previous_runtime_fingerprint=p['baseline_runtime_fingerprint'],runtime_projection_producer_root=own['root_commit'])
        manifest['loader_environment']['PATH']=str(runtime)+os.pathsep+str(helper.GIT.parent)+r';C:\Windows\System32'
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest)
        need(manifest['executable']['sha256']==old['executable']['sha256'] and
            [r['sha256'] for r in manifest['resolved_libraries']]==[r['sha256'] for r in old['resolved_libraries']],'same_physical_model_binary_code')
        save(OUT/'runtime.json',manifest);save(OUT/'asset-copy.json',dict(complete=True,original_assets=assets,only_INI_source_paths_changed=True))
        spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(OUT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=512*MIB,maximum_processes=4),worker_lock=str(D/'Locks/p8-longwall519-smoke.lock'),artifact_directories={})
        need(supported_specification(spec),'normal_production_gate_schema');save(OUT/'gate-specification.json',spec)
        gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate');process=read(OUT/'native-gate/process/result.json')
        save(OUT/'smoke-result.json',dict(gate=gate,process=process,models_executed=False,scientific_execution_admitted=False))
        need(natural(process) and gate['assertion_status']=='passed' and gate['validity']=='valid','actual_longwall_Native_gate_smoke')
        cases=list(ET.parse(OUT/'native-gate/native.xml').iter('testcase'))
        need(len(cases)==1 and cases[0].get('classname')+'.'+cases[0].get('name')==ID and
            not list(cases[0].iter('failure')) and not list(cases[0].iter('skipped')),'one_pure_decoder_no_other_test_bodies')
        need(source_closure(SDK)==closure,'new_SDK_stays_clean')
        _,after,_=basis(p);need(after==closure,'old_code_and_SDK_unchanged_after_smoke')
        save(OUT/'protected-runtime-inputs.json',{str(path):record(path) for path in [OUT/'runtime.json',SDK/'Scripts/StructTrain/TimeLearner/windows_process.py',*runtime.iterdir()]})
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
            runtime_manifest=ref(OUT/'runtime.json'),actual_pure_Native_smoke_passed=True,declared_native_wall_seconds=108000,
            executable_and_DLL_bytes_unchanged=True,original_assets_and_SDK_unchanged=True,source_closure=closure,
            independent_runtime_readback_and_scientific_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_runtime_projection');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_runtime519_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
