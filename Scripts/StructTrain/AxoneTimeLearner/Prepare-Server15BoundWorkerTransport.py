"""Package the admitted 0af P6 runtime for fresh private Windows worker copies.

This prepares files only. It grants no scientific execution or claims.
"""
import hashlib
import json
import os
import shutil
import socket
import sys
import zipfile
from pathlib import Path

ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')

def read(path):return json.loads(Path(path).read_bytes())
def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def record(path):return dict(bytes=path.stat().st_size,sha256=sha(path))
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def main():
    assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060'
    marker=read(DATA/'archive.root.json')
    assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017'
    native=DATA/'NativeChecks/main-evaluation-admission-full-0af2f8e0-01'
    verdict=read(native/'result.json')
    assert verdict['native_checks_passed'] is True and verdict['expected_cases']==25
    pointer=DATA/'Seals/main-evaluation-admission-full-0af2f8e0-01/pointer.archive.json'
    seal=read(pointer);manifest=DATA/seal['manifest_relative']
    assert sha(manifest)==seal['manifest']['sha256']=='f515837c863f4354d0235a800eec6b5571f7bf4c5c5f564658bdac103e5656fc'
    runtime_manifest=read(native/'runtime.json')
    assert runtime_manifest['source_closure']['root']['head']==ROOT
    cpp_job=read(DATA/'Reviews/compiled-bound-p6-211-cpp25-01/result.json')
    assert cpp_job['execution']=='completed' and cpp_job['validity']=='valid' and cpp_job['returncode']==0
    assert cpp_job['all_processes_closed'] and not cpp_job['descendants_terminated']
    runtime=DATA/'Runtime/0af2f8e0-main-p6-projection-01'
    paths=sorted(p for p in runtime.rglob('*')if p.is_file())
    assert paths and all(not p.is_symlink() and not p.is_junction()for p in runtime.rglob('*'))
    files={p.relative_to(runtime).as_posix():record(p)for p in paths}
    original=read(native/'runtime-files-before.json')
    # Native inventory uses either size or bytes, depending on producer version.
    normalized={k:dict(bytes=v.get('bytes',v.get('size')),sha256=v['sha256'])for k,v in original.items()}
    expected={k:v for k,v in normalized.items()if not(k.startswith('Lib.CMake/')and k.lower().endswith('.lib'))}
    assert files==expected, 'projection_differs_from_admitted_runtime'
    total=sum(r['bytes']for r in files.values())
    assert shutil.disk_usage(EXCHANGE).free>=64*1024**3+2*total
    out=EXCHANGE/'Runtime/0af2f8e0-01'
    assert not out.exists();out.mkdir(parents=True)
    compiler_out=EXCHANGE/'Tools/compiler-0af2f8e0-01'
    assert not compiler_out.exists();compiler_out.mkdir(parents=True)
    compiler=Path(runtime_manifest['compiler']['path'])
    assert sha(compiler)==runtime_manifest['compiler']['sha256']
    shutil.copy2(compiler,compiler_out/'cl.exe')
    compiler_transport=dict(kind='axone_worker_compiler_reference_transport',schema_version=1,
        compiler_origin=runtime_manifest['compiler'],compiler_executed_on_worker=False)
    write(compiler_out/'transport.json',compiler_transport)
    package=out/'runtime.zip'
    with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_STORED)as archive:
        for path in paths:archive.write(path,path.relative_to(runtime).as_posix())
    assert files=={p.relative_to(runtime).as_posix():record(p)for p in paths}
    transport=dict(kind='axone_worker_runtime_transport',schema_version=1,preparation_complete=True,
        compiled_root_commit=ROOT,compiled_on='AQUA3060',compiler_helper_forcibly_closed=True,
        original_failed_build_owner_preserved=True,independent_cpp25_admission=record(pointer),
        admission_manifest_sha256=sha(manifest),models_executed_by_preparation=False,
        scientific_execution_authorized=False,compiled_source_closure=runtime_manifest['source_closure'],
        build_flags=runtime_manifest['build_flags'],files=files,package=dict(name='runtime.zip',**record(package)),
        compiler_transport_sha256=sha(compiler_out/'transport.json'))
    write(out/'transport.json',transport)
    print(json.dumps(dict(complete=True,files=len(files),runtime_bytes=total,package_bytes=package.stat().st_size,
        output=str(out),scientific_execution_authorized=False)))
    return 0

if __name__=='__main__':raise SystemExit(main())
