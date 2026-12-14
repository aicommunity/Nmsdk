"""Compile an exact prepared P8 SDK with a bounded compiler count; no models."""
import argparse
import json
import os
import socket
import subprocess
import sys
import traceback
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True)
    p.add_argument('--family', choices=('managed_sequence','local_retention','local_sequence'), default='managed_sequence')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--compiler-jobs', type=int, choices=(1,2,3), default=1)
    a = p.parse_args()
    assert socket.gethostname().upper() == 'AQUA3060'
    ctl = Path(r'C:\Projects\nmsdk-axone-control')
    data = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    sdk = Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8]
    assert a.output.resolve().is_relative_to(ctl) and not a.output.exists()
    a.output.mkdir(parents=True)
    git = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH'] = str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
    sys.path[:0] = [str(sdk), str(sdk/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    if a.family=='local_sequence':
        import generate_arbor_local_sequence_contract as declaration
    elif a.family=='local_retention':
        import generate_arbor_local_retention_contract as declaration
    else:
        import generate_arbor_managed_sequence_contract as declaration
    state = dict(kind='axone_arbor_sequence_build', root_commit=a.root_commit, finished=False,
        complete=False, full_sdk_compiled=False, models_executed=False, compiler_jobs=a.compiler_jobs, family=a.family, phase='preflight')

    def save():
        (a.output/'result.json').write_text(json.dumps(state, indent=2)+'\n')

    save()
    try:
        before = source_closure(sdk)
        assert before['root']['head'] == a.root_commit and all(v['status']=='' for v in before.values())
        raw = subprocess.check_output([git,'-C',str(sdk),'show',a.root_commit+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes().replace(b'\r\n',b'\n')
        for name, value in declaration.contracts(sdk).items():
            actual = json.loads((sdk/name).read_bytes())
            declaration.validate(actual, sdk)
            assert actual == value
        state.update(source_before=before, phase='full_sdk_build')
        save()
        short = a.root_commit[:8]
        namespace={'local_sequence':'arbor-local-sequence','local_retention':'arbor-local-retention','managed_sequence':'arbor-sequence'}[a.family]
        build = Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-'+namespace+'-release-01')
        runtime = data/'Runtime'/(short+'-'+namespace+'-release-01')
        evidence = data/'Builds'/('build-'+namespace+'-'+short+'-01')
        assert all(not x.exists() for x in (build,runtime,evidence))
        settings = dict(Action='all',VcpkgRoot=r'C:\Projects\vcpkg-5cad',QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
            CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe',NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
            BuildRoot=str(build),RuntimeRoot=str(runtime),DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',
            EvidenceRoot=str(evidence),PythonExecutable=sys.executable,Jobs=a.compiler_jobs,
            PreflightTargets=['Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/'+{'local_retention':'AxoneLocalTraining','local_sequence':'AxoneArborLocalSequence','managed_sequence':'AxoneArborManagedSequence'}[a.family]+'.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborTrainingBinding.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj'])
        if a.family=='local_sequence':
            settings['PreflightTargets']=[
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneLocalTraining.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborManagedSequence.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborTrainingBinding.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborLocalSequence.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj']
        # A JSON settings file and PowerShell splatting preserve real named
        # parameters and the string array across the native command boundary.
        settings_path = a.output/'build-settings.json'
        settings_path.write_text(json.dumps(settings,indent=2)+'\n')
        wrapper = a.output/'invoke-build.ps1'
        profile = str(sdk/'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1')
        wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=Get-Content -LiteralPath '"+str(settings_path)+"' -Raw | ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '"+profile+"' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        with (a.output/'build.stdout.log').open('xb') as stdout, (a.output/'build.stderr.log').open('xb') as stderr:
            result = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(wrapper)], stdout=stdout, stderr=stderr, creationflags=0x08000000)
        state['build_profile_returncode'] = result.returncode
        state['source_after'] = source_closure(sdk)
        save()
        assert state['source_after'] == before
        assert result.returncode == 0
        actual = json.loads((evidence/'build-result.json').read_bytes())
        assert actual['completed'] and actual['error'] is None
        assert all(actual[k]==0 for k in ('configure_exit','build_exit','deployment_exit'))
        assert len(actual['preflight_exits'])==len(settings['PreflightTargets']) and all(r['exit_code']==0 for r in actual['preflight_exits'])
        state.update(complete=True,full_sdk_compiled=True,phase='compiled_native_acceptance_pending')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save()
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
