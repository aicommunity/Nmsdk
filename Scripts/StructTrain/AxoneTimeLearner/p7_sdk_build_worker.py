"""One bounded private SDK phase; never launch a scientific executable."""
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BRANCH='work/axone_timelearner/102-p7-full-sdk-build'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-full-sdk-build-v1.json'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value,reason):
    if not value:raise ValueError(reason)


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def memory_available():
    class Status(C.Structure):
        _fields_=[('length',C.c_uint32),('load',C.c_uint32)]+[(n,C.c_uint64) for n in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended_virtual')]
    value=Status();value.length=C.sizeof(Status)
    query=C.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx;query.argtypes=[C.POINTER(Status)];query.restype=C.c_int
    need(bool(query(C.byref(value))),'P7_build_memory_query');return value.available_physical


def cache(path):
    result={}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line or line.startswith(('#','//')) or ':' not in line or '=' not in line:continue
        key,rest=line.split(':',1);kind,value=rest.split('=',1);result[key]=(kind,value)
    return result


def profile(reference_cache,new_cache,sdk,build,runtime,protocol):
    old=cache(reference_cache);new=cache(new_cache)
    fixed={'BUILD_TESTING','BUILD_SHARED_LIBS','CMAKE_BUILD_TYPE','CMAKE_CXX_STANDARD','CMAKE_GENERATOR',
        'CMAKE_C_FLAGS','CMAKE_CXX_FLAGS','CMAKE_C_FLAGS_RELEASE','CMAKE_CXX_FLAGS_RELEASE','QT_VERSION_MAJOR',
        'NO_MOTION_CONTROL','VCPKG_MANIFEST_FEATURES','VCPKG_TARGET_TRIPLET','VCPKG_HOST_TRIPLET','NMSDK_BUILD_PARALLEL_JOBS'}
    keys=sorted({k for k,(t,v) in old.items() if t=='BOOL' and k.startswith(('RDK_','NMSDK_','VCPKG_')) and k!='VCPKG_MANIFEST_INSTALL'}|(fixed&old.keys()))
    differences=[{'key':k,'reference':old[k][1],'actual':new.get(k,(None,None))[1]} for k in keys if k not in new or new[k][1]!=old[k][1]]
    need(not differences,'P7_build_semantic_cache_difference:'+json.dumps(differences))
    for key in ('CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_C_COMPILER','CMAKE_CXX_COMPILER','Qt5_DIR','VCPKG_INSTALLED_DIR','NMSDK_PYTHON'):
        if key in old:need(key in new and Path(old[key][1]).samefile(Path(new[key][1])),'P7_build_tool_path:'+key)
    for key,path in [('CMAKE_HOME_DIRECTORY',sdk),('CMAKE_CACHEFILE_DIR',build),('VCPKG_MANIFEST_DIR',sdk),
                     ('NMSDK_RESOURCE_ROOT',sdk/'Bin'),('NMSDK_DEPLOY_ROOT',runtime)]:
        need(key in new and Path(new[key][1]).samefile(path),'P7_build_private_path:'+key)
    need(new['VCPKG_MANIFEST_INSTALL'][1]=='OFF','P7_build_dependency_install_must_stay_off')
    ref_root=Path(protocol['reference_source_root'])
    need(Path(new['CMAKE_TOOLCHAIN_FILE'][1]).samefile(sdk/'cmake/vcpkg_toolchain_from_env.cmake') and
        digest(sdk/'cmake/vcpkg_toolchain_from_env.cmake')==digest(ref_root/'cmake/vcpkg_toolchain_from_env.cmake'),
        'P7_build_toolchain_content')
    for name in ('vcpkg.json','vcpkg-configuration.json','CMakePresets.json'):
        before,after=ref_root/name,sdk/name
        need(before.exists()==after.exists() and (not before.exists() or digest(before)==digest(after)), 'P7_build_manifest_or_preset_changed:'+name)
    return {'semantic_options_equal':True,'semantic_options':{k:new[k][1] for k in keys},
        'permitted_dependency_install_difference':{'reference':old['VCPKG_MANIFEST_INSTALL'][1],'actual':'OFF'},
        'compiler_sha256':digest(Path(new['CMAKE_CXX_COMPILER'][1])),
        'reference_cache_sha256':digest(reference_cache),'private_cache_sha256':digest(new_cache)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source-root','sdk-root','build-root','runtime-root','setup-evidence','configure-evidence','build-evidence','artifact-root'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--action',choices=('setup','configure','build'),required=True);p.add_argument('--root-commit',required=True)
    a=p.parse_args();source=a.source_root.resolve(strict=True);sdk=a.sdk_root.resolve();build=a.build_root.resolve();runtime=a.runtime_root.resolve()
    artifacts=a.artifact_root.resolve(strict=True)
    need(socket.gethostname().upper()=='AQUA3060' and source.is_relative_to(CONTROL) and
        sdk.parent==Path(r'C:\Projects\nmsdk-axone-sdks') and build.parent==Path(r'C:\Projects\nmsdk-axone-builds') and
        runtime.parent==DATA/'Runtime' and artifacts.is_relative_to(DATA/'Reviews'), 'P7_build_worker_scope')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(source),str(source/SCRIPTS)]
    result={'kind':'axone_P7_private_sdk_build_phase','schema_version':1,'action':a.action,'complete':False,
        'models_executed':False,'native_tests_executed':False}
    try:
        protocol=json.loads((source/PROTOCOL).read_bytes());reference_cache=Path(protocol['reference_cache'])
        result['available_memory_before_phase']=memory_available()
        need(result['available_memory_before_phase']>=protocol['minimum_start_available_memory_bytes'],'P7_build_memory_reservation')
        environment=dict(os.environ,VSCMD_SKIP_SENDTELEMETRY='1',VSLANG='1033')
        if a.action=='setup':
            need(not sdk.exists() and not a.setup_evidence.exists(),'P7_build_setup_fresh_paths')
            command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(source/(SCRIPTS+'Initialize-Server15-reference-v4.ps1')),
                '-RootCommit',a.root_commit,'-RootBranch',BRANCH,'-ModuleWorkBranch',BRANCH,'-CloneRoot',str(sdk),
                '-ReferenceRoot',protocol['reference_source_root'],'-EvidenceRoot',str(a.setup_evidence),'-ExpectedVolumeSerial','CC129017']
        else:
            need(sdk.exists() and (a.setup_evidence/'initialization.json').is_file(),'P7_build_requires_prepared_sdk')
            reference=cache(reference_cache)
            command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(sdk/(SCRIPTS+'Build-Server15.ps1')),
                '-Action',a.action,'-VcpkgRoot',protocol['vcpkg_root'],'-QtRoot',protocol['qt_root'],
                '-CMakeExecutable',reference['CMAKE_COMMAND'][1],'-NinjaExecutable',reference['CMAKE_MAKE_PROGRAM'][1],
                '-BuildRoot',str(build),'-RuntimeRoot',str(runtime),'-DependencyRoot',protocol['existing_dependency_root'],
                '-EvidenceRoot',str(a.configure_evidence if a.action=='configure' else a.build_evidence),
                '-PythonExecutable',sys.executable,'-Jobs',str(protocol['compile_jobs']),'-UseExistingDependencies']
            if a.action=='build':
                result['cache_before_build']=profile(reference_cache,build/'CMakeCache.txt',sdk,build,runtime,protocol)
                command+=['-PreflightTargets',protocol['preflight_object']]
        result['command']=command
        with (artifacts/(a.action+'.stdout.log')).open('xb') as stdout,(artifacts/(a.action+'.stderr.log')).open('xb') as stderr:
            completed=subprocess.run(command,cwd=artifacts,env=environment,stdout=stdout,stderr=stderr,
                timeout=protocol['worker_wall_seconds'][a.action]-60,creationflags=subprocess.CREATE_NO_WINDOW)
        result['subprocess_returncode']=completed.returncode
        need(completed.returncode==0,'P7_build_phase_command_failed:'+a.action)
        if a.action=='setup':
            initialized=json.loads((a.setup_evidence/'initialization.json').read_bytes())
            need(initialized['completed'] is True and initialized['root_commit']==a.root_commit,'P7_build_setup_incomplete')
            log=(artifacts/'setup.stdout.log').read_text(encoding='utf-8',errors='replace')
            errors=[line for line in log.splitlines() if any(token in line.lower() for token in ('error:','fatal:','input/output error'))]
            need(not errors,'P7_build_setup_git_errors:'+json.dumps(errors[:10]))
            observed=subprocess.run([GIT,'-C',str(sdk/'Bin'),'config','--get','index.sparse'],capture_output=True,check=True)
            need(observed.stdout.strip()==b'true','P7_build_Bin_sparse_index_required');result['Bin_sparse_index']=True
        else:
            evidence=a.configure_evidence if a.action=='configure' else a.build_evidence
            completed_build=json.loads((evidence/'build-result.json').read_bytes())
            need(completed_build['completed'] is True,'P7_build_script_not_complete')
            result['cache_after_phase']=profile(reference_cache,build/'CMakeCache.txt',sdk,build,runtime,protocol)
            if a.action=='build':
                need(completed_build['build_exit']==completed_build['deployment_exit']==0,'P7_build_targets_or_deploy_failed')
                result['executables']=[{'name':name+'.exe','bytes':(runtime/(name+'.exe')).stat().st_size,
                    'sha256':digest(runtime/(name+'.exe'))} for name in protocol['targets']]
        result['complete']=True
    except Exception:result['error']=traceback.format_exc()
    finally:
        try:
            spec=importlib.util.spec_from_file_location('P7_sdk_compiler_cleanup',source/(SCRIPTS+'framed_artifact_probe_worker.py'))
            cleanup=importlib.util.module_from_spec(spec);spec.loader.exec_module(cleanup)
            result['owned_service_cleanup']=cleanup.close_owned_compiler_helpers(source,allow_msvc=a.action!='setup',memory_bytes=2*1024**3,maximum_processes=64)
        except Exception:result['cleanup_error']=traceback.format_exc();result['complete']=False
    with (Path.cwd()/'phase-result.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result.get(k) for k in ('action','complete','error','cleanup_error')}))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
