"""Package the actual new runtime only after its first captured CPP33 succeeds."""
import contextlib,hashlib,importlib.util,io,json,os,shutil,socket,sys,time,traceback,zipfile
from pathlib import Path
from types import SimpleNamespace
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(p,v):
    with Path(p).open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
out=CTL/'new-host-runtime-package-225-02';assert not out.exists();out.mkdir()
state=dict(kind='axone_new_host_runtime_package_owner',finished=False,complete=False,models_executed=False,scientific_execution_authorized=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    deadline=time.monotonic()+9*3600;owner_path=CTL/'engineering-host33-b80d969b-01-owner/result.json'
    while True:
        owner=read(owner_path)
        if owner['finished']:break
        assert time.monotonic()<deadline,'cpp33_wait_limit';time.sleep(5)
    assert owner['complete'] and owner['models_executed']is False
    native=DATA/'NativeChecks/engineering-host33-b80d969b-01';verdict=read(native/'result.json');process=read(native/'native-gate/process/result.json')
    assert verdict['native_checks_passed'] and verdict['expected_cases']==33 and process['all_processes_closed']
    assert process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed' and not process['descendants_terminated']
    s=importlib.util.spec_from_file_location('new_host_package_sealer',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(s);s.loader.exec_module(seal);pointer=DATA/'Seals/engineering-host33-b80d969b-01/pointer.archive.json'
    with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2**31,maximum_files=1000000))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    runtime_manifest=read(native/'runtime.json');assert runtime_manifest['source_closure']['root']['head']==ROOT and source_closure(SDK)==runtime_manifest['source_closure']
    runtime=DATA/'Runtime/engineering-host33-b80d969b-01-projection';paths=sorted(p for p in runtime.rglob('*')if p.is_file())
    files={p.relative_to(runtime).as_posix():record(p)for p in paths}
    original=read(native/'runtime-files-before.json');expected={k:dict(bytes=v.get('bytes',v.get('size')),sha256=v['sha256'])for k,v in original.items()}
    assert files==expected and files and shutil.disk_usage(EXCHANGE).free>=64*1024**3+2*sum(v['bytes']for v in files.values())
    target=EXCHANGE/'Runtime/b80d969b-01';compiler_out=EXCHANGE/'Tools/compiler-b80d969b-01'
    assert not target.exists() and not compiler_out.exists();target.mkdir(parents=True);compiler_out.mkdir(parents=True)
    compiler=Path(runtime_manifest['compiler']['path']);assert record(compiler)['sha256']==runtime_manifest['compiler']['sha256']
    shutil.copy2(compiler,compiler_out/'cl.exe')
    write(compiler_out/'transport.json',dict(kind='axone_worker_compiler_reference_transport',schema_version=1,compiler_origin=runtime_manifest['compiler'],compiler_executed_on_worker=False))
    with zipfile.ZipFile(target/'runtime.zip','x',compression=zipfile.ZIP_STORED)as z:
        for path in paths:z.write(path,path.relative_to(runtime).as_posix())
    assert files=={p.relative_to(runtime).as_posix():record(p)for p in paths}
    artifact=read(owner_path.parent/'compiled-artifact-admission.json')
    transport=dict(kind='axone_worker_runtime_transport',schema_version=1,preparation_complete=True,compiled_root_commit=ROOT,
        compiled_on='AQUA3060',compiler_helper_forcibly_closed=artifact['auxiliary_exception']is not None,
        original_failed_build_owner_preserved=artifact['auxiliary_exception']is not None,independent_cpp33_admission=record(pointer),
        admission_manifest_sha256=read(pointer)['manifest']['sha256'],models_executed_by_preparation=False,scientific_execution_authorized=False,
        compiled_source_closure=runtime_manifest['source_closure'],build_flags=runtime_manifest['build_flags'],files=files,
        package=dict(name='runtime.zip',**record(target/'runtime.zip')),compiler_transport_sha256=record(compiler_out/'transport.json')['sha256'])
    write(target/'transport.json',transport);state.update(complete=True,files=len(files),runtime_fingerprint=runtime_manifest['runtime_fingerprint'],transport=str(target/'transport.json'))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
