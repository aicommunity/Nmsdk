"""One actual /Zs check of the changed M4 test unit, never models or linking."""
import argparse,ctypes,hashlib,importlib.util,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args()
SOURCE=a.source;LOG=Path.cwd();sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
spec=importlib.util.spec_from_file_location('shared_m4_argv',BASE/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)
state=dict(kind='axone_shared_m4_actual_msvc_syntax',finished=False,complete=False,models_executed=False,native_tests_executed=False,full_SDK_compiled=False,object_files_emitted=False)
def save():(LOG/'syntax.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    context=read(C/'arbor-compiler-context-221-01/result.json');old=Path(context['source_root'])
    assert context['complete']and not context['models_executed']and not context['compiler_executed']and context['context_root']=='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7'
    assert record(context['cache']['path'])==context['cache']
    name='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp';rows=[r for r in context['commands']if r['workspace_path']==name];assert len(rows)==1
    original=helper.argv(rows[0]['command']);compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
    assert os.path.samefile(original[0],compiler),'compiler_file_identity'
    before=record(compiler);adapted=[];skip=False
    for arg in original[1:]:
        if skip:skip=False;continue
        low=arg.lower();assert not arg.startswith('@')and not low.startswith(('/yc','/yu','/fa','/fr'))
        if low in('/fo','/fd','/fp'):skip=True;continue
        if low.startswith(('/fo','/fd','/fp'))or low in('/c','-c','/fs','/showincludes'):continue
        assert low not in('/link','/ld','/e','/ep','/p')
        arg=arg.replace(str(old),str(BASE)).replace(old.as_posix(),BASE.as_posix())
        for prefix in('Libraries/Nmsdk-PulseLib/Core','Tests/Integration'):
            arg=arg.replace(str(BASE/Path(prefix)),str(SOURCE/Path(prefix))).replace((BASE/Path(prefix)).as_posix(),(SOURCE/Path(prefix)).as_posix())
        adapted.append(arg)
    assert not skip and any(a in(str(SOURCE/name),(SOURCE/name).as_posix())for a in adapted)
    cmake=SOURCE/'Tests/Integration/Libraries/CMakeLists.txt';text=cmake.read_bytes()
    assert b'Test_PulseLib_AxoneNativeProbe.cpp\n    Test_PulseLib_PassiveDendriticTransfer.cpp PROPERTIES' in text and b'NMSDK_AXONE_CORPUS_ROOT='in text
    assert not any('NMSDK_AXONE_CORPUS_ROOT'in v for v in adapted)
    definition='/DNMSDK_AXONE_CORPUS_ROOT="'+SOURCE.as_posix()+'"'
    adapted+=[definition,'/I'+str(BASE/'Libraries/Nmsdk-PulseLib/Core'),'/I'+str(BASE/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'),'/I'+str(BASE/'Tests/Integration/Libraries'),'/Zs']
    state.update(published_CMake=record(cmake),published_CMake_added_definition=definition,short_and_long_compiler_names_same_file=True);save()
    response=LOG/'syntax.rsp';response.write_text(subprocess.list2cmdline(adapted)+'\n')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat')
    wrapper=LOG/'syntax.cmd';wrapper.write_bytes(('@echo off\r\ncall "'+str(vcvars)+'" x64 -vcvars_ver=14.40.33807 >nul\r\nif errorlevel 1 exit /b %errorlevel%\r\n"'+str(compiler)+'" @"'+str(response)+'"\r\nexit /b %errorlevel%\r\n').encode())
    with(LOG/'syntax.stdout.log').open('xb')as stdout,(LOG/'syntax.stderr.log').open('xb')as stderr:
        done=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(wrapper)],cwd=LOG,stdout=stdout,stderr=stderr,creationflags=0x08000000)
    state.update(returncode=done.returncode,workspace_path=name,source=record(SOURCE/name),arguments=adapted,compiler=before,context_cache=context['cache']);save()
    assert done.returncode==0 and record(compiler)==before and record(context['cache']['path'])==context['cache']
    assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in LOG.rglob('*')if p.is_file())
    state.update(complete=True,actual_translation_units_syntax_checked=1);save()
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenJobObjectW
    opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];opening.restype=api.W.HANDLE
    request=read(LOG/'request.json');owned=read(LOG/'owned-process.json');assert owned['pid']==os.getpid()and request['job_name']==owned['job_name']
    handle=opening(4,False,owned['job_name']);assert handle
    try:
        deadline=time.monotonic()+120;observations=[]
        while True:
            remaining=[pid for pid in api.pids(handle)if pid!=os.getpid()]
            if not remaining or time.monotonic()>=deadline:break
            observations.append(dict(unix=time.time(),job_member_pids=remaining));time.sleep(2)
        state.update(auxiliary_observations=observations,job_other_members_before_main_exit=remaining)
    finally:api.close(handle)
except Exception:state.update(complete=False,error=traceback.format_exc())
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
