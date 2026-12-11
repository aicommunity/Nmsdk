"""Copy the qualified P8 runtime to a private peer deployment; no codegen.

One pure decoder Native body checks the actual gate, loader and Job backend.
It does not initialize a neuron model or qualify numerical equivalence.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-peer580-source-01'
RECEIVER=OWN/'git-receiver'
NODE=socket.gethostname().upper()
OUT=C/('p8-peer580-'+NODE.lower()+'-01')
JOB=OUT/'owned-job'
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
PROJECTION='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'
MIB,GIB=1024**2,1024**3
ACCEPTED573=dict(bytes=962,sha256='a9b5b8d41c615142d95b858d5384116b88154728b6796351196d32a9aadd9aed')
EXIT573='134414480202442361'
MANIFEST=dict(bytes=16368,sha256='ff1be4cd886b7d9f4dfc6925dde37a65396b7bd7c5db875345565fa0f939fc80')
TRANSPORT=dict(bytes=1231,sha256='928cd09be071e3611974109f02b589ef065f68cc39dcdbddc856171d4eee944f')
MARKER=dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4')


def need(condition,reason):
    if not condition:raise ValueError('P8_peer580_'+reason)


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file');return dict(bytes=before.st_size,sha256=sha)


def read(path):
    need(0<Path(path).stat().st_size<=MIB,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def command(label,*args,stdin=None):
    done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false',*args],stdin=stdin,capture_output=True,timeout=120,creationflags=0x08000000)
    need(len(done.stdout)+len(done.stderr)<=4*MIB,'bounded_git_output')
    for suffix,data in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
        with (OUT/(label+'-'+suffix)).open('xb') as stream:stream.write(data)
    need(done.returncode==0,'git_'+label);return done.stdout


def git(label,repo,*args):return command(label,'-C',str(repo),*args).decode().strip()


def source_blob(label,repo,commit,path):return command(label,'-C',str(repo),'show',commit+':'+path)


def bootstrap():
    need(os.name=='nt' and NODE=='MINIPC' and os.environ.get('USERNAME','').casefold()=='user','authorized_actual_user')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    source=read(OWN/'source.json');packs=source['packs']
    need(not RECEIVER.exists() and len(packs)==2 and [r['name'] for r in packs]==['root.pack','Bin.pack'] and
        [r['repository_path'] for r in packs]==['','Bin'],'fresh_finite_receiver')
    for n,row in enumerate(packs):
        path=OWN/row['name'];need(0<row['bytes']<=MIB and record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_source_pack')
        target=RECEIVER/row['repository_path'];target.mkdir(parents=True,exist_ok=False)
        command('receiver-init-'+str(n),'init','--bare','--quiet',str(target))
        with path.open('rb') as stream:command('receiver-import-'+str(n),'-C',str(target),'index-pack','--stdin',stdin=stream)
    save(OUT/'user-owned-Git-bootstrap.json',dict(complete=True,node=NODE,user=os.environ['USERNAME'],
        global_safe_directory_modified=False,old_receivers_and_SDKs_modified=False))


def declaration():
    need(os.name=='nt' and NODE=='MINIPC','authorized_peer')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer580_source' and len(own['files'])==3,'source_descriptor')
    for n,row in enumerate(own['files']):
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==source_blob('source-'+str(os.getpid())+'-'+str(n),RECEIVER,own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    need(git('source-link-'+str(os.getpid()),RECEIVER,'rev-parse',own['root_commit']+':Bin')==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==source_blob('policy-'+str(os.getpid()),RECEIVER/'Bin',own['bin_commit'],own['policy_workspace_path']) and p==dict(
        kind='axone_P8_peer580_runtime',schema_version=1,node='MINIPC',SDK_root=PROJECTION,SDK_path=str(SDK),
        baseline_runtime=MANIFEST,compiler_transport=TRANSPORT,expected_runtime_fingerprint=FP,
        compiled_fixture579_proof=dict(bytes=672,sha256='10ae0eab8c988e5248cafc2bf5b2453d1120325505752cc28726e08340f4e4a8'),
        compiled_fixture_binding_required=True,
        Native_pure_decoder_ID=ID,declared_native_wall_seconds=108000,native_memory_bytes=512*MIB,native_maximum_processes=4,
        compiler_allowed=False,models_allowed=False,Train_allowed=False,Cal_allowed=False,Test_allowed=False,
        Native_pure_decoder_allowed=True,numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
        maximum_output_bytes=256*MIB,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    prefix=C/'p8-peer573-minipc-01';v=read(prefix/'verification.json');closed=read(prefix/'owner.json')
    need(record(prefix/'verification.json')==ACCEPTED573 and
        v['complete'] is v['all_repositories_clean'] is v['already_accepted_projection_commit_imported'] is True and
        v['shared_storage_write_verified'] is v['old_SDK_immutable'] is True and
        v['projection_root']==PROJECTION and v['repository_count']==8 and natural(closed) and
        closed==read(prefix/'owned-job/result.json') and
        closed['process_times']['creation_filetime']=='134414479109019861' and
        closed['process_times']['exit_filetime']==EXIT573 and closed['job_name']==
        'Local\\AxoneWorker-601eda14-96a0-4ae8-83d5-aecd84dd29af','accepted_actual_clean573')
    for n,path in enumerate(('Scripts/StructTrain/AxoneTimeLearner/windows_owned_worker.py',
        'Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/runtime.py','Scripts/StructTrain/TimeLearner/native_gate.py')):
        need((SDK/path).read_bytes()==source_blob('SDK-helper-'+str(os.getpid())+'-'+str(n),SDK,PROJECTION,path),'actual_clean_SDK_helpers')
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.TimeLearner import windows_process,native_gate
    need(Path(windows_process.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py').resolve() and
        Path(native_gate.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/native_gate.py').resolve(),'actual_new_gate_and_backend_modules')
    return own,p


def fixture_basis():
    prefix=C/'p8-peer579-minipc-01';v=read(prefix/'verification.json');closed=read(prefix/'owner.json')
    need(record(prefix/'verification.json')==dict(bytes=672,sha256='10ae0eab8c988e5248cafc2bf5b2453d1120325505752cc28726e08340f4e4a8') and
        v['complete'] is v['alias_created'] is v['SDK_unchanged'] is True and
        v['Native_executed'] is v['models_executed'] is v['global_CRT_changed'] is False and
        v['producer_root']=='8399104859d1bf0d5592f30c72d44c07ef0ed0d2' and
        closed==read(prefix/'owned-job/result.json') and natural(closed) and
        closed['process_times']['creation_filetime']=='134414539407718612' and
        closed['process_times']['exit_filetime']=='134414539467717827' and closed['job_name']==
        'Local\\AxoneWorker-750a7552-4897-49cc-a7dd-b4bc79849d5d','actual_closed579_fixture_preparation')
    binding=prefix/'fixture-alias.json';need(record(binding)==dict(bytes=5784,
        sha256='858e739d52e5db541102ad494aa58de0514822c3feeb1d2add9654e5d831e278'),'exact_fixture_binding')
    value=read(binding);alias=Path(value['path'])
    need(str(alias)==r'C:\Projects\nmsdk-axone-sdks\686dbaf1' and alias.is_junction() and
        alias.resolve(strict=True)==SDK.resolve(strict=True) and value['target']==str(SDK) and
        value['execution_SDK_root']==PROJECTION and value['compiled_fixture_path_only'] is True and
        value['original_686_commit_attested'] is False and len(value['fixtures'])==6,'actual_declared_compiled_path')
    for row in value['fixtures']:
        source=Path(row['source']['path']);compiled=Path(row['compiled_path'])
        need(source.is_relative_to(SDK/'Bin') and compiled==alias/'Bin'/row['workspace_path'] and
            os.path.samefile(source,compiled) and record(source)==record(compiled)==
            {k:row['source'][k] for k in ('bytes','sha256')},'same_immutable_discovery_fixture_bytes')
    return dict(preparation=ref(prefix/'verification.json'),binding=ref(binding),
        execution_SDK=str(SDK),execution_SDK_root=PROJECTION,compiled_fixture_path_only=True,
        original_686_commit_attested=False)


def shared_basis():
    errors=[]
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        try:
            root=Path(candidate);need(record(root/'archive.root.json')==MARKER,'exact_shared_marker')
            need(read(root/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','identified_15E')
            base=root/'Reviews/p8-longwall-runtime519-01';transport=root/'Reviews/p8-peer532-assets-01'
            need(record(base/'runtime.json')==MANIFEST and record(transport/'transport.json')==TRANSPORT,'exact_qualified_basis_bytes')
            need(record(base/'verification.json')==dict(bytes=2368,sha256='a8cd82843a93450ba3f34079292d092777e41696891886edfa65e7cda761f4eb') and
                read(base/'verification.json')['complete'] is True and
                record(root/'Reviews/p8-longwall-readback520-01/verification.json')==dict(bytes=1140,
                sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762'),'independently_accepted519_520_basis')
            return root,base,transport
        except Exception:errors.append(dict(root=candidate,error=traceback.format_exc()))
    save(OUT/'shared-access-refusal.json',dict(complete=False,candidates=errors));raise ValueError('P8_peer580_shared_basis_unavailable')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,Native_launch_consumed=False,Train_executed=False,
        Cal_executed=False,Test_executed=False,numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration();fixtures=fixture_basis();root,base,transport=shared_basis();old=read(base/'runtime.json')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        closure=source_closure(SDK);need(closure==old['source_closure'] and len(closure)==8 and closure['root']['head']==PROJECTION,
            'exact_qualified_eight_repository_context')
        need(old['runtime_fingerprint']==FP and old['runtime_identity']==runtime_content_identity(old) and
            digest_json(old['runtime_identity'])==FP,'qualified_content_identity')
        runtime=OUT/'runtime';runtime.mkdir(exist_ok=False)
        records=[old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
        names={Path(r['path']).name for r in records};source=base/'runtime'
        need(len(records)==len(names)==20 and {v.name for v in source.iterdir()}==names,'exact_twenty_flat_assets')
        assets={}
        for r in records:
            name=Path(r['path']).name;path=source/name;need(record(path)==dict(bytes=r['size'],sha256=r['sha256']),'original_qualified_asset')
            shutil.copyfile(path,runtime/name);need(record(runtime/name)==record(path),'exact_private_asset_copy');assets[name]=record(path)
        provenance=OUT/'compiler-provenance';provenance.mkdir(exist_ok=False);compiler=transport/'compiler-cl.exe'
        need(record(compiler)==dict(bytes=old['compiler']['size'],sha256=old['compiler']['sha256']),'qualified_compiler_provenance_copy')
        shutil.copyfile(compiler,provenance/'cl.exe')
        manifest=copy.deepcopy(old);manifest.update(executable=file_record(runtime/Path(old['executable']['path']).name),
            app_ini=file_record(runtime/Path(old['app_ini']['path']).name),compiler=file_record(provenance/'cl.exe'),
            resolved_libraries=[file_record(runtime/Path(r['path']).name) for r in old['resolved_libraries']],
            runtime_auxiliary_files={k:file_record(runtime/Path(r['path']).name) for k,r in old['runtime_auxiliary_files'].items()},
            windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
        manifest['loader_environment']['PATH']=str(runtime)+os.pathsep+str(GIT.parent)+r';C:\Windows\System32'
        manifest['compiled_fixture_context']=fixtures
        need(manifest['build_flags']==old['build_flags'] and runtime_content_identity(manifest)==old['runtime_identity'],'locations_only_no_semantic_flag_changes')
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        need(manifest['runtime_fingerprint']==FP,'exact_same_content_FP');verify_runtime(manifest);save(OUT/'runtime.json',manifest)
        save(OUT/'deployment.json',dict(complete=True,node=NODE,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            basis=ref(base/'runtime.json'),compiler_transport=ref(transport/'transport.json'),
            original_519_build_flags_retained_as_basis_not_new_deployment_authorship=True,
            all_twenty_assets_byte_identical=True,INI_rewritten=False,compiler_provenance_copied_not_executed=True,assets=assets))
        spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(OUT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=512*MIB,maximum_processes=4),worker_lock=str(OUT/'pure-native.lock'),artifact_directories={})
        need(supported_specification(spec),'normal_native_gate');save(OUT/'gate-specification.json',spec)
        state.update(Native_launch_consumed=True,Native_executed=None)
        gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate');native=read(OUT/'native-gate/process/result.json')
        state['Native_executed']=(OUT/'native-gate/process/owned-process.json').is_file()
        save(OUT/'smoke-result.json',dict(gate=gate,process=native,models_executed=False,numerical_equivalence_attested=False))
        need(natural(native) and gate['assertion_status']=='passed' and gate['validity']=='valid' and
            audit_junit(OUT/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_pure_successful_Native_body')
        need(native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured','actual_terminal_capture')
        process=OUT/'native-gate/process';identity=read(process/'owned-process.json')
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(identity['creation_filetime']==native['process_times']['creation_filetime'] and identity['job_name']==native['job_name'] and
            read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_kernel_bound_late_handshake')
        mappings=read(process/'loaded-files.json');need(type(mappings) is list and len(mappings)==native['observed_module_files'],'actual_observed_module_count')
        for row in mappings:need(file_record(Path(row['path']))==row,'actual_mapped_file_bytes')
        need(source_closure(SDK)==closure and fixture_basis()==fixtures and
            record(base/'runtime.json')==MANIFEST and record(transport/'transport.json')==TRANSPORT,
            'unchanged_SDK_and_baseline_after_smoke')
        for name,value in assets.items():need(record(runtime/name)==record(source/name)==value,'old_and_copied_assets_unchanged')
        verify_runtime(manifest)
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],node=NODE,
            runtime_fingerprint=FP,runtime_manifest=ref(OUT/'runtime.json'),source_closure=closure,
            copied_assets=20,actual_pure_Native_smoke_passed=True,Native_executed=True,observed_module_files=len(mappings),
            independent_readback_and_numerical_admission_still_required=True)
        state['compiled_fixture_context']=fixtures
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_peer_runtime');OUT.mkdir(exist_ok=False);bootstrap();declaration()
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_peer580_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
