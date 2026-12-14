"""Private source setup, metadata tests and compile-only P7 code checks on .15."""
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

QT=Path(r'C:\Qt\5.15.2\msvc2019_64')
VCVARS=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
REFERENCE=Path(r'C:\Projects\nmsdk-axone-sdks\e61b9117')


def need(value,reason):
    if not value:raise RuntimeError(reason)


def file_record(path):
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def available_memory():
    class Status(C.Structure):
        _fields_=[('length',C.c_uint32),('load',C.c_uint32)]+[(name,C.c_uint64) for name in
            ('total_physical','available_physical','total_pagefile','available_pagefile',
             'total_virtual','available_virtual','available_extended_virtual')]
    status=Status();status.length=C.sizeof(Status)
    query=C.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx
    query.argtypes=[C.POINTER(Status)];query.restype=C.c_int
    need(bool(query(C.byref(status))),'P7_service_memory_query_failed')
    return status.available_physical


def argv(command):
    shell=C.WinDLL('shell32',use_last_error=True);count=C.c_int()
    parse=shell.CommandLineToArgvW;parse.argtypes=[C.c_wchar_p,C.POINTER(C.c_int)];parse.restype=C.POINTER(C.c_wchar_p)
    memory=parse(command,C.byref(count));need(bool(memory),'P7_compile_argv_failed')
    try:return [memory[i] for i in range(count.value)]
    finally:
        free=C.WinDLL('kernel32').LocalFree;free.argtypes=[C.c_void_p];free.restype=C.c_void_p;free(memory)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--action',choices=('setup','python','metadata','object'),required=True)
    p.add_argument('--source-root',type=Path,required=True);p.add_argument('--artifact-root',type=Path,required=True)
    p.add_argument('--sdk-root',type=Path,required=True);p.add_argument('--root-commit',required=True)
    a=p.parse_args();source=a.source_root.resolve(strict=True);artifacts=a.artifact_root.resolve();sdk=a.sdk_root.resolve()
    need(socket.gethostname().upper()=='AQUA3060' and source.is_relative_to(CONTROL) and
        artifacts.is_relative_to(DATA/'Reviews') and sdk.parent==Path(r'C:\Projects\nmsdk-axone-sdks'), 'P7_probe_scope')
    result={'kind':'axone_robustness_window_service_phase','schema_version':1,'action':a.action,'complete':False,
            'neuron_models_created':0,'scientific_windows_executed':0}
    try:
        result['available_physical_memory_before_phase']=available_memory()
        need(result['available_physical_memory_before_phase']>=4*1024**3,'P7_service_memory_reserve')
        environment=dict(os.environ,VSCMD_SKIP_SENDTELEMETRY='1',VSLANG='1033',PATH=str(QT/'bin')+';'+os.environ.get('PATH',''))
        if a.action=='setup':
            need(not artifacts.exists() and not sdk.exists(),'P7_source_setup_requires_fresh_paths');artifacts.mkdir(parents=True)
            initializer=source/'Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v3.ps1'
            result['initializer']=file_record(initializer)
            command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
                '-RootCommit',a.root_commit,'-RootBranch','work/axone_timelearner/100-robustness-window-runner',
                '-ModuleWorkBranch','work/axone_timelearner/100-robustness-window-runner',
                '-CloneRoot',str(sdk),'-ReferenceRoot',str(REFERENCE),'-EvidenceRoot',str(artifacts/'sdk-source-evidence'),
                '-ExpectedVolumeSerial','CC129017']
        elif a.action=='python':
            command=[sys.executable,'-I','-S','-B',str(source/'Scripts/StructTrain/AxoneTimeLearner/test_robustness_batches.py')]
            environment['AXONE_ROBUSTNESS_SOURCE_ROOT']=str(source)
        else:
            if a.action=='metadata':
                exe=artifacts/'window_metadata_probe.exe'
                compile_args=['cl.exe','/nologo','/std:c++20','/EHsc','/O2','/MD','/DNDEBUG','/DQT_CORE_LIB','/DQT_NO_DEBUG',
                    '/I'+str(QT/'include'),'/I'+str(QT/'include/QtCore'),str(sdk/'Tests/Integration/Support/AxoneRobustnessWindowProbe.cpp'),
                    '/Fo'+str(artifacts/'window_metadata_probe.obj'),'/Fe'+str(exe),'/link','/LIBPATH:'+str(QT/'lib'),'Qt5Core.lib','kernel32.lib']
            else:
                reference_build=Path(r'C:\Projects\nmsdk-axone-builds\e61b9117-release-01')
                observed=subprocess.run([r'C:\Qt\Tools\Ninja\ninja.exe','-C',str(reference_build),'-t','compdb'],capture_output=True,check=True)
                rows=json.loads(observed.stdout);matches=[r for r in rows if r.get('file','').replace('\\','/').endswith('/Test_PulseLib_AxoneCanonicalStudy.cpp')]
                need(len(matches)==1,'P7_reference_compile_command_missing');original=matches[0]
                compile_args=[]
                for token in argv(original['command']):
                    if token.startswith(('/Fo','/Fd')):continue
                    if token.startswith('-DNMSDK_AXONE_CORPUS_ROOT='):
                        token='-DNMSDK_AXONE_CORPUS_ROOT="'+str(sdk).replace('\\','/')+'"'
                    else:token=token.replace(str(REFERENCE),str(sdk)).replace(str(REFERENCE).replace('\\','/'),str(sdk).replace('\\','/'))
                    compile_args.append(token)
                compile_args+=['/Fo'+str(artifacts/'window_native_compile_only.obj'),'/Fd'+str(artifacts/'window_native_private.pdb')]
                (artifacts/'reference-compile-command.json').write_text(json.dumps(original,indent=2)+'\n',encoding='utf-8')
                result['reference_command_new_source_and_private_outputs_only']=compile_args
            batch=artifacts/(a.action+'-compile.cmd')
            batch.write_text('@echo off\ncall "'+str(VCVARS)+'" > "'+str(artifacts/(a.action+'-environment.log'))+'" 2>&1\n'+
                'if errorlevel 1 exit /b %errorlevel%\n'+subprocess.list2cmdline(compile_args)+'\nexit /b %errorlevel%\n',encoding='utf-8',newline='\r\n')
            command=['cmd.exe','/d','/c',str(batch)]
        with (artifacts/(a.action+'.stdout.log')).open('xb') as stdout,(artifacts/(a.action+'.stderr.log')).open('xb') as stderr:
            completed=subprocess.run(command,cwd=artifacts,env=environment,stdout=stdout,stderr=stderr,
                timeout=750 if a.action=='setup' else 540 if a.action=='object' else 150,creationflags=subprocess.CREATE_NO_WINDOW)
        need(completed.returncode==0,'P7_'+a.action+'_phase_failed')
        if a.action=='setup':
            initialized=json.loads((artifacts/'sdk-source-evidence/initialization.json').read_bytes())
            need(initialized['completed'] is True and initialized['root_commit']==a.root_commit,'P7_source_sdk_not_prepared')
            result['source_sdk_prepared']=True
        elif a.action=='python':
            stderr=(artifacts/'python.stderr.log').read_bytes()
            need(b'Ran 12 tests' in stderr and b'skipped' not in stderr,'P7_batch_tests_inventory');result['tests_passed']=12
        elif a.action=='metadata':
            completed=subprocess.run([str(exe),str(source)],env=environment,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
            (artifacts/'metadata-probe.stdout.log').write_bytes(completed.stdout);(artifacts/'metadata-probe.stderr.log').write_bytes(completed.stderr)
            need(completed.returncode==0,'P7_metadata_probe_failed');probe=json.loads(completed.stdout)
            need(probe['checks_passed']==20 and probe['neuron_models_created']==0 and probe['native_window_tests_executed']==0 and
                Path(probe['loaded_qt_core']).resolve(strict=True)==(QT/'bin/Qt5Core.dll').resolve(strict=True),'P7_metadata_probe_scope_changed')
            result['metadata_probe']=probe;result['executable']=file_record(exe)
        else:
            obj=artifacts/'window_native_compile_only.obj';need(obj.is_file() and obj.stat().st_size>0,'P7_native_object_missing')
            result['native_object']=file_record(obj);result['native_sdk_linked']=False
        result['complete']=True
    except Exception:result['error']=traceback.format_exc()
    finally:
        try:
            spec=importlib.util.spec_from_file_location('P7_service_cleanup',source/'Scripts/StructTrain/AxoneTimeLearner/framed_artifact_probe_worker.py')
            cleanup=importlib.util.module_from_spec(spec);spec.loader.exec_module(cleanup)
            memory,processes=(2*1024**3,64) if a.action=='setup' else (2*1024**3,32) if a.action=='object' else (512*1024**2,8)
            result['owned_service_cleanup']=cleanup.close_owned_compiler_helpers(source,allow_msvc=a.action in ('metadata','object'),
                memory_bytes=memory,maximum_processes=processes)
        except Exception:
            result['cleanup_error']=traceback.format_exc();result['complete']=False
    with (Path.cwd()/'phase-result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({k:result.get(k) for k in ('action','complete','error')}))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
