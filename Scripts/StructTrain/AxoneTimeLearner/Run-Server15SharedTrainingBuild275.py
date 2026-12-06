"""Compile a fresh full SDK and enumerate216 fixtures; calculate no models."""
import argparse,json,os,socket,subprocess,sys,traceback
from pathlib import Path
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root-commit',required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
    ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/args.root_commit[:8]
    assert args.output.resolve().is_relative_to(ctl)and not args.output.exists();args.output.mkdir()
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(sdk)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    state=dict(kind='axone_shared_training216_full_application_build',root_commit=args.root_commit,finished=False,complete=False,
        models_executed=False,physical_tests_executed=0,compiler_jobs=2,full_sdk_compiled=False,actual_shared_translation_unit_compiled=False)
    def save():(args.output/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(sdk);assert before['root']['head']==args.root_commit
        published=subprocess.check_output([git,'-C',str(sdk),'show',args.root_commit+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
        assert published==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
        protocol=read(sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-full-sdk-v1.json')
        assert protocol['kind']=='axone_shared_training_full_sdk_protocol'and protocol['runtime_execution_allowed']is False
        short=args.root_commit[:8];build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-axone-shared-release-01')
        runtime=data/'Runtime'/(short+'-axone-shared-release-01');evidence=data/'Builds'/('build-axone-shared-'+short+'-01')
        assert all(not p.exists()for p in(build,runtime,evidence)),'first_compiler_attempt_required'
        settings=dict(Action='all',VcpkgRoot=r'C:\Projects\vcpkg-5cad',QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
            CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe',NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
            BuildRoot=str(build),RuntimeRoot=str(runtime),DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',
            EvidenceRoot=str(evidence),PythonExecutable=sys.executable,Jobs=2,
            PreflightTargets=['Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborInterleavedTraining.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborSharedTraining.cpp.obj'],
            Targets=['NeuroModelerConsole','Test_PulseLib_StorageComponents'])
        assert settings['PreflightTargets']==protocol['preflight_targets']and settings['Targets']==protocol['full_targets']and settings['Jobs']==protocol['compiler_jobs']
        settings_path=args.output/'build-settings.json';settings_path.write_text(json.dumps(settings,indent=2)+'\n')
        wrapper=args.output/'invoke-build.ps1';profile=str(sdk/'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1')
        wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=[IO.File]::ReadAllText('"+str(settings_path)+"')|ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '"+profile+"' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        # Parse the ACTUAL generated PowerShell wrapper before the compiler.
        code="$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(wrapper)+"',[ref]$t,[ref]$e);if($e.Count){exit 1}"
        checked=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000);assert checked.returncode==0
        state.update(source_before=before,phase='first_full_build',build_root=str(build),runtime_root=str(runtime),evidence_root=str(evidence));save()
        with(args.output/'build.stdout.log').open('xb')as stdout,(args.output/'build.stderr.log').open('xb')as stderr:
            done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(wrapper)],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state.update(build_profile_returncode=done.returncode,source_after=source_closure(sdk));save()
        assert state['source_after']==before and done.returncode==0
        actual=read(evidence/'build-result.json')
        assert actual['completed']and actual['error']is None and all(actual[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
        assert [r['target']for r in actual['preflight_exits']]==settings['PreflightTargets']and all(r['exit_code']==0 for r in actual['preflight_exits'])
        exe=runtime/'Test_PulseLib_StorageComponents.exe'
        with(args.output/'native-inventory.stdout.log').open('xb')as stdout,(args.output/'native-inventory.stderr.log').open('xb')as stderr:
            inventory=subprocess.run([str(exe),'--gtest_list_tests'],cwd=runtime,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        assert inventory.returncode==0 and (args.output/'native-inventory.stdout.log').stat().st_size<=2*1024**2
        ids=set();suite=None
        for line in(args.output/'native-inventory.stdout.log').read_text(errors='replace').splitlines():
            if line and not line.startswith(' ')and line.split('#',1)[0].strip().endswith('.'):suite=line.split('#',1)[0].strip()[:-1]
            elif suite and line.startswith('  ')and line.strip():ids.add(suite+'.'+line.strip().split()[0])
        expected=protocol['expected_test_ids'];assert len(expected)==len(set(expected))==216 and set(expected)<=ids
        assert source_closure(sdk)==before
        state.update(complete=True,full_sdk_compiled=True,actual_shared_translation_unit_compiled=True,actual_interleaved_translation_unit_compiled=True,
            linked_required_native_test_inventory=216,phase='real_native_execution_and_science_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
