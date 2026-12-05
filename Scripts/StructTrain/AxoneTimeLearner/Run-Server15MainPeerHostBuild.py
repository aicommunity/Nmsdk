"""First host-admission runtime build: one real syntax preflight, one compiler."""
import argparse,ctypes,hashlib,json,os,socket,subprocess,sys,traceback
from ctypes import wintypes
from pathlib import Path
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def arguments(command):
    shell=ctypes.WinDLL('shell32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    parse=shell.CommandLineToArgvW;parse.argtypes=[wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_int)];parse.restype=ctypes.POINTER(wintypes.LPWSTR)
    free=kernel.LocalFree;free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p
    count=ctypes.c_int();ptr=parse(command,ctypes.byref(count));assert ptr
    try:return[ptr[i]for i in range(count.value)]
    finally:free(ctypes.cast(ptr,ctypes.c_void_p))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8];out=a.output.resolve()
    assert out.is_relative_to(CTL)and not out.exists();out.mkdir()
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','');sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import main_peer_host_contract as host
    state=dict(kind='axone_main_peer_host_runtime_build',root_commit=a.root_commit,finished=False,complete=False,
        models_executed=False,full_sdk_compiled=False,compiler_jobs=1,phase='source_preflight')
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(sdk);assert before['root']['head']==a.root_commit and all(v['status']==''for v in before.values())
        raw=subprocess.check_output([GIT,'-C',str(sdk),'show',a.root_commit+':'+host.SCRIPTS+Path(__file__).name],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
        for name,value in host.contracts(lambda n:(sdk/n).read_bytes()).items():assert json.loads((sdk/name).read_bytes())==value
        original=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');previous=source_closure(original)
        assert all(v==previous[k]for k,v in before.items()if k not in('root','Bin'))
        old_build=Path(r'C:\Projects\nmsdk-axone-builds\0af2f8e0-main-p6-release-01');cache=old_build/'CMakeCache.txt';cache_before=record(cache)
        rows=json.loads(subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-t','compdb'],cwd=old_build,creationflags=0x08000000))
        matches=[r for r in rows if Path(r['file']).resolve()==(original/host.UNIT).resolve()];assert len(matches)==1
        row=matches[0];argv=arguments(row['command']);compiler=Path(argv[0]).resolve(strict=True)
        assert compiler==Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
        adapted=[];skip=False
        for arg in argv[1:]:
            if skip:skip=False;continue
            low=arg.lower();assert not arg.startswith('@')and not low.startswith(('/yc','/yu','/fa','/fr'))
            if low in('/fo','/fd','/fp'):skip=True;continue
            if low.startswith(('/fo','/fd','/fp'))or low in('/c','-c','/fs','/showincludes'):continue
            assert low not in('/link','/ld','/e','/ep','/p')
            adapted.append(arg.replace(str(original),str(sdk)).replace(original.as_posix(),sdk.as_posix()))
        assert not skip;adapted.append('/Zs')
        rsp=out/'canonical-syntax.rsp';rsp.write_text(subprocess.list2cmdline(adapted)+'\n',encoding='utf-8')
        vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat')
        wrapper=out/'canonical-syntax.cmd';wrapper.write_text('@echo off\ncall "'+str(vcvars)+'" x64 -vcvars_ver=14.40.33807 >nul\nif errorlevel 1 exit /b %errorlevel%\n"'+str(compiler)+'" @"'+str(rsp)+'"\nexit /b %errorlevel%\n')
        state.update(source_before=before,phase='actual_canonical_unit_syntax',original_compile_command=row);save()
        with(out/'syntax.stdout.log').open('xb')as stdout,(out/'syntax.stderr.log').open('xb')as stderr:
            check=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(wrapper)],cwd=out,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state.update(syntax_returncode=check.returncode,syntax_source=record(sdk/host.UNIT));save()
        assert check.returncode==0 and source_closure(original)==previous and record(cache)==cache_before
        short=a.root_commit[:8];build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-main-peer-host-release-01')
        runtime=DATA/'Runtime'/(short+'-main-peer-host-release-01');evidence=DATA/'Builds'/('build-main-peer-host-'+short+'-01')
        assert all(not path.exists()for path in(build,runtime,evidence))
        settings=dict(Action='all',VcpkgRoot=r'C:\Projects\vcpkg-5cad',QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
            CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe',NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
            BuildRoot=str(build),RuntimeRoot=str(runtime),EvidenceRoot=str(evidence),
            DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',PythonExecutable=sys.executable,Jobs=1,
            PreflightTargets=['Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj'])
        path=out/'build-settings.json';path.write_text(json.dumps(settings,indent=2)+'\n')
        wrapper=out/'invoke-build.ps1';wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=Get-Content -LiteralPath '"+str(path)+"' -Raw | ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '"+str(sdk/host.SCRIPTS/'Build-Server15.ps1')+"' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        state['phase']='first_full_single_compiler_build';save()
        with(out/'build.stdout.log').open('xb')as stdout,(out/'build.stderr.log').open('xb')as stderr:
            result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(wrapper)],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state.update(build_profile_returncode=result.returncode,source_after=source_closure(sdk));save()
        assert state['source_after']==before and result.returncode==0
        built=json.loads((evidence/'build-result.json').read_bytes())
        assert built['completed']and built['error']is None and all(built[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
        assert len(built['preflight_exits'])==1 and built['preflight_exits'][0]['exit_code']==0
        state.update(complete=True,full_sdk_compiled=True,phase='new_cpp33_and_physical_qualifications_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
