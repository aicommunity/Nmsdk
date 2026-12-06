"""Compile changed schema1/schema2 helpers and read actual parents without NModel."""
import ctypes as C,json,os,re,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');OUT=CTL/'p7-retained-cpp242-qualification-01';SOURCE=OUT/'source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SDK)];from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times
from Scripts.StructTrain.TimeLearner.runtime import file_record
LOG=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-retained-cpp242-01');ART=OUT/'cpp-artifacts'
assert not LOG.exists()and not ART.exists();LOG.mkdir();ART.mkdir()
state=dict(kind='axone_retained_P7_CPP_runtime_metadata',finished=False,complete=False,models_created=0,Native_attestation_produced=False,P7_native_binding_admitted=False,
    compilation_reason='changed shared schema1 and new schema2 Runtime/Catalog/Control code',probes=[],compiler_auxiliaries_observed=[],compiler_auxiliaries_closed=[])
def save():(LOG/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def close_owned_compiler_auxiliaries():
    """Only handles to our exact Job members and exact installed MSVC images."""
    api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
    request=json.loads(Path('request.json').read_bytes());owned=json.loads(Path('owned-process.json').read_bytes());assert owned['pid']==os.getpid()and request['job_name']==owned['job_name']
    job=open_job(4,False,owned['job_name']);assert job
    try:
        handle=open_process(0x101001,False,os.getpid());assert handle
        try:
            assert api.identity(handle)['creation_filetime']==owned['creation_filetime']
            belongs=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(belongs)));assert belongs.value
        finally:api.close(handle)
        deadline=time.monotonic()+3
        while set(api.pids(job))!={os.getpid()}and time.monotonic()<deadline:time.sleep(.1)
        toolset=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin').resolve(strict=True)
        images=[p.resolve(strict=True)for name in('vctip.exe','mspdbsrv.exe')for p in toolset.rglob(name)]
        for pid in api.pids(job):
            if pid==os.getpid():continue
            handle=open_process(0x101001,False,pid)
            if not handle:continue
            try:
                identity=api.identity(handle);image=Path(identity['executable']).resolve(strict=True)
                belongs=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(belongs)));assert belongs.value
                state['compiler_auxiliaries_observed'].append(dict(pid=pid,**identity,job_membership_verified=True,image_record=file_record(image)));save()
                assert any(os.path.samefile(image,expected)for expected in images),'unexpected_owned_process_not_terminated'
                before=file_record(image);api.check(api.terminate_process(handle,0));assert api.wait(handle,10000)==0
                assert api.identity(handle)==identity and file_record(image)==before
                state['compiler_auxiliaries_closed'].append(dict(pid=pid,**identity,image_record=before,job_membership_verified=True,terminated_by_this_metadata_worker=True,exit_times=exited_process_times(api,handle)));save()
            finally:api.close(handle)
        assert set(api.pids(job))=={os.getpid()}
    finally:api.close(job)
save()
try:
    cache=Path(r'C:\Projects\nmsdk-axone-builds\b80d969b-main-peer-host-release-01\CMakeCache.txt');cache_record=file_record(cache);text=cache.read_text()
    compiler=Path(re.search(r'^CMAKE_CXX_COMPILER:STRING=(.+)$',text,re.M)[1]);qt=Path(re.search(r'^Qt5Core_DIR:PATH=(.+)$',text,re.M)[1]).parents[2]
    assert str(compiler).lower().endswith(r'msvc\14.40.33807\bin\hostx64\x64\cl.exe')and qt==Path(r'C:\Qt\5.15.2\msvc2019_64')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
    specs=[('schema1','AxoneRobustnessWindowProbe.cpp',[str(SOURCE)]),('schema2','AxoneRetainedP7ParentProbe.cpp',[r'E:\Nmsdk-AxoneTimeLearner-Data',str(CTL/'retained-main235-catalog-join-01/result.json'),str(SOURCE)])]
    for label,filename,args in specs:
        exe=ART/(label+'.exe');cmd=ART/(label+'-compile.cmd')
        command='call "'+str(vcvars)+'" -vcvars_ver=14.40 > "'+str(LOG/(label+'-environment.log'))+'" 2>&1 && "'+str(compiler)+'" '
        command+='/nologo /std:c++20 /EHsc /O2 /MD /DNDEBUG /DQT_CORE_LIB /DQT_NO_DEBUG /I"'+str(qt/'include')+'" /I"'+str(qt/'include/QtCore')+'" '
        command+='"'+str(SOURCE/'Tests/Integration/Support'/filename)+'" /Fo"'+str(ART/(label+'.obj'))+'" /Fe"'+str(exe)+'" /link /LIBPATH:"'+str(qt/'lib')+'" Qt5Core.lib'
        cmd.write_text('@echo off\n'+command+'\nexit /b %errorlevel%\n',newline='\r\n')
        row=dict(label=label,compiler_returncode=None,probe_returncode=None);state['probes'].append(row);save()
        with (LOG/(label+'-compile.stdout.log')).open('xb')as stdout,(LOG/(label+'-compile.stderr.log')).open('xb')as stderr:
            done=subprocess.run(['cmd.exe','/d','/c',str(cmd)],stdout=stdout,stderr=stderr,cwd=ART,timeout=300,creationflags=0x08000000)
        row['compiler_returncode']=done.returncode;save();assert done.returncode==0
        done=subprocess.run([str(exe),*args],capture_output=True,env=dict(os.environ,PATH=str(qt/'bin')+';'+os.environ.get('PATH','')),cwd=ART,timeout=600,creationflags=0x08000000)
        (LOG/(label+'-probe.stdout.log')).write_bytes(done.stdout);(LOG/(label+'-probe.stderr.log')).write_bytes(done.stderr);row['probe_returncode']=done.returncode;save();assert done.returncode==0
        value=json.loads(done.stdout);assert len(value['checks'])==value['checks_passed']
        if label=='schema1':assert value['checks_passed']==39 and value['actual_source_batches_checked']==270 and value['neuron_models_created']==value['native_window_tests_executed']==0
        else:assert value['checks_passed']==64 and value['schema2_batches_checked']==540 and value['actual_retained_parents']==10 and value['models_created']==0 and value['P7_native_binding_admitted']is False
        assert Path(value['loaded_qt_core'])==qt/'bin/Qt5Core.dll';row.update(probe=value,executable=file_record(exe));save()
    assert file_record(cache)==cache_record
    close_owned_compiler_auxiliaries()
    state.update(complete=True,compiler_profile=cache_record,dependencies=[file_record(p)for p in(compiler,vcvars,qt/'lib/Qt5Core.lib',qt/'bin/Qt5Core.dll')])
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
