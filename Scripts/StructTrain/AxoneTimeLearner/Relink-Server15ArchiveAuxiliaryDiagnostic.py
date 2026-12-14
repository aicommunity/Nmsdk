"""Relink a declared auxiliary diagnostic; never substitute for full SDK acceptance."""
from __future__ import annotations
import argparse
import copy
import ctypes
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys

def require(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(path.read_bytes())
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')

def argv(command):
    api=ctypes.windll.shell32.CommandLineToArgvW;api.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)]
    api.restype=ctypes.POINTER(ctypes.c_wchar_p);count=ctypes.c_int();values=api(command,ctypes.byref(count))
    require(bool(values),'diagnostic_command_parse_failed')
    try:return [values[i] for i in range(count.value)]
    finally:ctypes.windll.kernel32.LocalFree(ctypes.cast(values,ctypes.c_void_p))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--spec',type=Path,required=True);args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    spec=read(args.spec);require(spec['kind']=='axone_archive_auxiliary_diagnostic_recipe' and spec['schema_version']==1,'diagnostic_recipe_required')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');sdk=Path(spec['base_sdk']);build=Path(spec['base_build'])
    original_runtime=data/'Runtime/8ed2c815-release-01';base_gate=data/'NativeChecks/archive-symmetry-diagnostic-smoke-8ed2c815-01'
    work=Path(spec['work']);runtime=data/'AuxiliaryRuntime'/spec['id'];output=data/'NativeChecks'/spec['id']
    require(work.is_relative_to(Path(r'C:\Projects\nmsdk-axone-aux')) and not work.exists() and not runtime.exists() and not output.exists(),'fresh_auxiliary_namespace_required')
    sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    initial_closure=source_closure(sdk);original_manifest=read(base_gate/'runtime.json')
    require(initial_closure==original_manifest['source_closure'],'auxiliary_base_source_changed')
    for replacement in spec['overrides']:
        require(file_record(Path(replacement['file']))['sha256']==replacement['sha256'],'auxiliary_source_payload_changed')
    work.mkdir(parents=True);runtime.mkdir(parents=True);output.mkdir(parents=True)
    write(output/'diagnostic-recipe.json',spec);write(output/'producer.json',file_record(Path(__file__)))
    lock_path=data/'Locks/native-worker.lock';lock=lock_path.open('a+b');lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    try:
        raw=subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-t','compdb','-x'],cwd=build)
        compilation=json.loads(raw);(output/'base-compilation-database.json').write_bytes(raw)
        products=[];commands=[]
        for index,replacement in enumerate(spec['overrides']):
            choices=[item for item in compilation if item['output'].replace('\\','/')==replacement['base_object']]
            require(len(choices)==1,'auxiliary_compile_unit_not_unique');command=argv(choices[0]['command'])
            obj=work/f'override{index}.obj';source=Path(replacement['file']);old_source=sdk/replacement['base_source']
            require(str(old_source) in command,'auxiliary_compile_source_not_exact')
            command=[str(source) if item==str(old_source) else '/Fo'+str(obj) if item.startswith('/Fo') else
                     '/Fd'+str(work/f'override{index}.pdb') if item.startswith('/Fd') else item for item in command]
            command.insert(command.index('-c'),'/I'+str(old_source.parent));commands.append(command)
            with (output/f'compile{index}.log').open('xb') as stream:
                result=subprocess.run(command,cwd=build,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            require(result.returncode==0 and obj.is_file(),'auxiliary_object_compilation_failed');products.append(obj)
        links=[item for item in compilation if item['output'].endswith('/Test_PulseLib_StorageComponents.exe') and 'vs_link_exe' in item['command']]
        require(len(links)==1,'auxiliary_base_link_not_unique')
        matched=re.search(r' -- (\S+link\.exe) /nologo (.*?) /out:.*? /implib:.*? /pdb:.*? /version:0\.0 /machine:x64 /INCREMENTAL:NO /subsystem:console',links[0]['command'])
        require(matched is not None,'auxiliary_link_contract_changed');inputs=argv(matched.group(2));reused=[]
        test_object=spec['overrides'][1]['base_object'].replace('/','\\')
        require(inputs.count(test_object)==1,'auxiliary_test_object_not_unique')
        inputs=[str(products[1]) if item==test_object else item for item in inputs]
        inputs.insert(0,str(products[0]))
        for item in inputs:
            if item.lower().endswith(('.obj','.lib')):
                path=Path(item);candidate=path if path.is_absolute() else build/path
                if not candidate.is_file():
                    choices=[Path(directory)/path for directory in os.environ['LIB'].split(';') if (Path(directory)/path).is_file()]
                    require(bool(choices),'auxiliary_link_input_missing:'+item);candidate=choices[0]
                reused.append(file_record(candidate.resolve(strict=True)))
        for source in original_runtime.rglob('*'):
            relative=source.relative_to(original_runtime)
            if 'Lib.CMake' in relative.parts or not source.is_file() or source.suffix.lower() in ('.pdb','.ilk'):continue
            destination=runtime/relative;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,destination)
        rsp=work/'link.rsp';inputs+=['/out:'+str(runtime/'Test_PulseLib_StorageComponents.exe'),'/implib:'+str(work/'diagnostic.lib'),
            '/pdb:'+str(work/'diagnostic.pdb'),'/version:0.0','/machine:x64','/INCREMENTAL:NO','/subsystem:console','/MANIFEST:EMBED']
        rsp.write_text(subprocess.list2cmdline(inputs),encoding='utf-8')
        link=[matched.group(1),'/nologo','@'+str(rsp)];commands.append(link)
        with (output/'link.log').open('xb') as stream:
            linked=subprocess.run(link,cwd=build,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        require(linked.returncode==0,'auxiliary_link_failed')
        write(output/'auxiliary-build.json',{'kind':'axone_auxiliary_two_unit_relink','schema_version':1,'acceptance_build':False,
            'base_source_closure':initial_closure,'commands':commands,'reused_or_overridden_link_inputs':reused,
            'new_objects':[file_record(p) for p in products],'source_overrides':spec['overrides']})
        for record in reused:require(file_record(Path(record['path']))==record,'auxiliary_link_input_changed')
        require(source_closure(sdk)==initial_closure,'auxiliary_build_changed_base_source')
    finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
    manifest=copy.deepcopy(original_manifest);manifest['executable']=file_record(runtime/'Test_PulseLib_StorageComponents.exe')
    manifest['app_ini']=file_record(runtime/'NeuroModelerConsole.ini');manifest['resolved_libraries']=[file_record(p) for p in sorted(runtime.rglob('*.dll'))]
    manifest['build_flags'].update(role='axone_auxiliary_archive_diagnostic_not_acceptance',
        source_override_recipe_sha256=hashlib.sha256(args.spec.read_bytes()).hexdigest(),
        auxiliary_build_record_sha256=hashlib.sha256((output/'auxiliary-build.json').read_bytes()).hexdigest())
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    write(output/'runtime.json',manifest)
    for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM'):
        value=manifest['loader_environment'].get(key)
        if value is None:os.environ.pop(key,None)
        else:os.environ[key]=value
    os.environ['TIMELEARNER_ARCHIVE_COMPARISON_TRACE']='1'
    gate_spec={'kind':'timelearner_native_test_gate','schema_version':7,'runtime_manifest':str(output/'runtime.json'),'source_root':str(sdk),
        'expected_test_ids':['NativeImageRestSnapshot.LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition'],
        'maximum_wall_seconds':300,'asan_options':'','cooperative_runtime_capture':True,
        'process_limits':{'memory_bytes':2147483648,'maximum_processes':8},'worker_lock':str(lock_path),'artifact_directories':{}}
    write(output/'gate-specification.json',gate_spec);gate=run_native_gate(output/'gate-specification.json',output/'native-gate')
    result={'kind':'axone_server15_native_gate','schema_version':1,'complete':True,'native_checks_passed':gate.get('assertion_status')=='passed',
        'expected_cases':1,'gate':gate,'scientific_verdict':None,'auxiliary_diagnostic_only':True,
        'base_source_commit':spec['base_source_commit'],'source_overrides':spec['overrides'],'acceptance_build':False}
    write(output/'result.json',result);print(json.dumps({'complete':True,'native_checks_passed':result['native_checks_passed'],'auxiliary_diagnostic_only':True}))

if __name__=='__main__':main()
