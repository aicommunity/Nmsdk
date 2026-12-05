"""Build the exact retained-window recorder in a new SDK/runtime namespace."""
import argparse,json,os,socket,subprocess,sys,traceback
from pathlib import Path
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
def read(p):return json.loads(Path(p).read_bytes())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060';sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8]
    out=a.output.resolve();assert out.is_relative_to(CTL)and not out.exists();out.mkdir()
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','');sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import retained_main_contract as contract
    state=dict(kind='axone_retained_main_runtime_build',root_commit=a.root_commit,finished=False,complete=False,
        models_executed=False,full_sdk_compiled=False,compiler_jobs=3,phase='source_preflight')
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(sdk);assert before['root']['head']==a.root_commit and all(v['status']==''for v in before.values())
        own='Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name
        raw=subprocess.check_output([GIT,'-C',str(sdk),'show',a.root_commit+':'+own],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
        contract.validate(read(sdk/contract.ADMISSION),sdk)
        original=source_closure(Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b'))
        assert all(v==original[k]for k,v in before.items()if k not in('root','Bin')),'production_modules_changed'
        short=a.root_commit[:8];build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-retained-main-continuation-release-01')
        runtime=DATA/'Runtime'/(short+'-retained-main-continuation-release-01');evidence=DATA/'Builds'/('build-retained-main-continuation-'+short+'-01')
        assert all(not x.exists()for x in(build,runtime,evidence))
        settings=dict(Action='all',VcpkgRoot=r'C:\Projects\vcpkg-5cad',QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
            CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe',NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
            BuildRoot=str(build),RuntimeRoot=str(runtime),EvidenceRoot=str(evidence),
            DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',PythonExecutable=sys.executable,Jobs=3,
            PreflightTargets=['Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj'])
        path=out/'build-settings.json';path.write_text(json.dumps(settings,indent=2)+'\n')
        wrapper=out/'invoke-build.ps1';wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=Get-Content -LiteralPath '"+str(path)+"' -Raw | ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '"+str(sdk/'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1')+"' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        state.update(source_before=before,phase='first_full_three_compiler_build');save()
        with(out/'build.stdout.log').open('xb')as stdout,(out/'build.stderr.log').open('xb')as stderr:
            process=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(wrapper)],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state.update(build_profile_returncode=process.returncode,source_after=source_closure(sdk));save()
        assert state['source_after']==before and process.returncode==0
        built=read(evidence/'build-result.json');assert built['completed']and built['error']is None and all(built[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
        assert len(built['preflight_exits'])==1 and built['preflight_exits'][0]['exit_code']==0
        state.update(complete=True,full_sdk_compiled=True,phase='cpp51_and_physical_qualifications_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
