"""Compile the complete interleaved SDK and all195 declared physical fixtures; run no models."""
import argparse,json,os,socket,subprocess,sys,traceback
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
    ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8]
    assert a.output.resolve().is_relative_to(ctl)and not a.output.exists();a.output.mkdir()
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(sdk)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    state=dict(kind='axone_interleaved195_full_application_build',root_commit=a.root_commit,finished=False,complete=False,
        models_executed=False,compiler_jobs=1,full_sdk_compiled=False,actual_P7_translation_unit_compiled=False,actual_P8_translation_unit_compiled=False,actual_interleaved_translation_unit_compiled=False)
    def save():(a.output/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(sdk);assert before['root']['head']==a.root_commit and all(v['status']==''for v in before.values())
        raw=subprocess.check_output([git,'-C',str(sdk),'show',a.root_commit+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
        for name in ('AxoneRobustnessWindow.inc','AxoneRobustnessWindowPlan.h','AxoneRetainedP7ParentPlan.h'):
            rel='Tests/Integration/Support/'+name;assert(sdk/rel).is_file()
            published=subprocess.check_output([git,'-C',str(sdk),'show',a.root_commit+':'+rel],creationflags=0x08000000)
            assert(sdk/rel).read_bytes().replace(b'\r\n',b'\n')==published
        short=a.root_commit[:8];build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-axone-admission-release-01')
        runtime=data/'Runtime'/(short+'-axone-admission-release-01');evidence=data/'Builds'/('build-axone-admission-'+short+'-01')
        assert all(not x.exists()for x in(build,runtime,evidence))
        settings=dict(Action='all',VcpkgRoot=r'C:\Projects\vcpkg-5cad',QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
            CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe',NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
            BuildRoot=str(build),RuntimeRoot=str(runtime),DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',
            EvidenceRoot=str(evidence),PythonExecutable=sys.executable,Jobs=1,
            PreflightTargets=['Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborInterleavedTraining.cpp.obj'],
            Targets=['NeuroModelerConsole','Test_PulseLib_StorageComponents'])
        settings_path=a.output/'build-settings.json';settings_path.write_text(json.dumps(settings,indent=2)+'\n')
        wrapper=a.output/'invoke-build.ps1';profile=str(sdk/'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1')
        wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=Get-Content -LiteralPath '"+str(settings_path)+"' -Raw | ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '"+profile+"' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        state.update(source_before=before,phase='first_full_build',build_root=str(build),runtime_root=str(runtime),evidence_root=str(evidence));save()
        with(a.output/'build.stdout.log').open('xb')as stdout,(a.output/'build.stderr.log').open('xb')as stderr:
            done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(wrapper)],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state.update(build_profile_returncode=done.returncode,source_after=source_closure(sdk));save()
        assert state['source_after']==before and done.returncode==0
        actual=json.loads((evidence/'build-result.json').read_bytes())
        assert actual['completed']and actual['error']is None and all(actual[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
        assert [r['target']for r in actual['preflight_exits']]==settings['PreflightTargets']and all(r['exit_code']==0 for r in actual['preflight_exits'])
        state.update(complete=True,full_sdk_compiled=True,actual_P7_translation_unit_compiled=True,actual_P8_translation_unit_compiled=True,actual_interleaved_translation_unit_compiled=True,phase='runtime_and_one_plus_ten_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
