"""Changed metadata helper plus actual canonical TU syntax; no NModel."""
import ctypes,hashlib,importlib.util,json,os,re,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
SOURCE=CTL/'authority-handoff251-qualification-02/source';LOG=Path.cwd();ART=LOG/'artifacts';ART.mkdir()
sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
spec=importlib.util.spec_from_file_location('handoff251_compiler_argv',BASE/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
state=dict(kind='axone_P7_authority_handoff_CPP_source',finished=False,complete=False,models_created=0,
    P7_native_binding_admitted=False,full_SDK_compiled=False,commands=[],auxiliary_observations=[])
def save():(LOG/'cpp.json').write_text(json.dumps(state,indent=2)+'\n')
def invoke(label,arguments,compiler,vcvars):
    response=ART/(label+'.rsp');response.write_text(subprocess.list2cmdline(arguments)+'\n')
    wrapper=ART/(label+'.cmd');wrapper.write_bytes(('@echo off\r\ncall "'+str(vcvars)+'" x64 -vcvars_ver=14.40.33807 >nul\r\n'
        'if errorlevel 1 exit /b %errorlevel%\r\n"'+str(compiler)+'" @"'+str(response)+'"\r\nexit /b %errorlevel%\r\n').encode())
    with(LOG/(label+'.stdout.log')).open('xb')as stdout,(LOG/(label+'.stderr.log')).open('xb')as stderr:
        done=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(wrapper)],cwd=ART,stdout=stdout,stderr=stderr,creationflags=0x08000000)
    state['commands'].append(dict(label=label,arguments=arguments,returncode=done.returncode));save();assert done.returncode==0,label
save()
try:
    build=Path(r'C:\Projects\nmsdk-axone-builds\3cafcc70-retained-p7-release-01');cache=build/'CMakeCache.txt';before=record(cache)
    compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat');qt=Path(r'C:\Qt\5.15.2\msvc2019_64')
    exe=ART/'retained-parent.exe'
    args=['/nologo','/std:c++20','/EHsc','/O2','/MD','/DNDEBUG','/DQT_CORE_LIB','/DQT_NO_DEBUG','/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),
        str(SOURCE/'Tests/Integration/Support/AxoneRetainedP7ParentProbe.cpp'),'/Fo'+str(ART/'retained-parent.obj'),'/Fe'+str(exe),'/link','/LIBPATH:'+str(qt/'lib'),'Qt5Core.lib']
    invoke('schema2-compile',args,compiler,vcvars)
    done=subprocess.run([str(exe),r'E:\Nmsdk-AxoneTimeLearner-Data',str(CTL/'retained-main235-catalog-join-01/result.json'),str(SOURCE)],
        capture_output=True,env=dict(os.environ,PATH=str(qt/'bin')+';'+os.environ.get('PATH','')),cwd=ART,creationflags=0x08000000)
    (LOG/'schema2-probe.stdout.log').write_bytes(done.stdout);(LOG/'schema2-probe.stderr.log').write_bytes(done.stderr)
    state['probe_returncode']=done.returncode;save();assert done.returncode==0
    probe=json.loads(done.stdout);assert probe['checks_passed']==len(probe['checks'])==94 and probe['schema2_batches_checked']==540 and probe['actual_retained_parents']==10
    assert probe['models_created']==0 and probe['P7_native_binding_admitted']is False and Path(probe['loaded_qt_core'])==qt/'bin/Qt5Core.dll'
    state.update(probe=probe,probe_executable=record(exe));save()
    target='Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj'
    commands=subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-C',str(build),'-t','commands',target],creationflags=0x08000000).decode().splitlines()
    command=[line for line in commands if ' -c 'in line and 'Test_PulseLib_AxoneCanonicalStudy.cpp'in line];assert len(command)==1
    original=helper.argv(command[0]);assert Path(original[0]).resolve()==compiler.resolve();adapted=[];skip=False
    for value in original[1:]:
        if skip:skip=False;continue
        low=value.lower();assert not value.startswith('@')and not low.startswith(('/yc','/yu','/fa','/fr'))
        if low in('/fo','/fd','/fp'):skip=True;continue
        if low.startswith(('/fo','/fd','/fp'))or low in('/c','-c','/fs','/showincludes'):continue
        assert low not in('/link','/ld','/e','/ep','/p')
        prefix='Tests/Integration';value=value.replace(str(BASE/Path(prefix)),str(SOURCE/Path(prefix))).replace((BASE/Path(prefix)).as_posix(),(SOURCE/Path(prefix)).as_posix())
        if value.startswith('-DNMSDK_AXONE_CORPUS_ROOT='):value=value.replace(BASE.as_posix(),SOURCE.as_posix())
        adapted.append(value)
    assert not skip and str(SOURCE/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp')in adapted
    adapted+=['/I'+str(BASE/'Tests/Integration/Libraries'),'/Zs'];invoke('actual-canonical-TU-syntax',adapted,compiler,vcvars)
    assert record(cache)==before
    state.update(complete=True,actual_canonical_translation_unit_syntax_checked=True,compiler=record(compiler),cache=before);save()
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);open_job=kernel.OpenJobObjectW
    open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    owned=read(LOG/'owned-process.json');assert owned['pid']==os.getpid()and read(LOG/'request.json')['job_name']==owned['job_name']
    job=open_job(4,False,owned['job_name']);assert job
    try:
        deadline=time.monotonic()+120
        while True:
            remaining=[pid for pid in api.pids(job)if pid!=os.getpid()]
            if not remaining or time.monotonic()>=deadline:break
            state['auxiliary_observations'].append(dict(unix=time.time(),job_member_pids=remaining));save();time.sleep(2)
        state['job_other_members_before_main_exit']=remaining
    finally:api.close(job)
except Exception:state['error']=traceback.format_exc();state['complete']=False
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
