[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
 [ValidateRange(1,6)][int]$Jobs=6
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$env:PATH=(Split-Path $git)+';'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-main-p6-release-01"
$runtime="$data\Runtime\$short-main-p6-release-01";$buildEvidence="$data\Builds\build-main-p6-$short-01"
$out="$control\bound-main-p6-build-$short-01"
foreach($path in @($out,$build,$runtime,$buildEvidence)){if(Test-Path -LiteralPath $path){throw "Fresh build namespace required: $path"}}
if(!(Test-Path -LiteralPath "$sdk\.git")){throw 'Prepare the exact clean SDK before building'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_bound_main_p6_build';schema_version=1;root_commit=$RootCommit;
 finished=$false;complete=$false;full_sdk_compiled=$false;models_executed=$false;
 native_admission_repeated=$false;jobs=$Jobs;phase='source_preflight';error=$null}
function Save-State {[IO.File]::WriteAllText("$out\state.json",($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
$verify=@'
import hashlib,json,pathlib,sys
s=pathlib.Path(sys.argv[1]);root=sys.argv[2];out=pathlib.Path(sys.argv[3]);sys.path.insert(0,str(s))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
closure=source_closure(s)
assert closure['root']['head']==root and all(v['status']=='' for v in closure.values())
base=s/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
index=json.loads((base/'P6/main-axone-evaluation-index.json').read_bytes())
assert index['runtime_execution_allowed'] and index['all_conditions_bound'] and len(index['bound_condition_ids'])==260
assert not index['unbound_condition_ids']
p=json.loads((base/'protocols/P6-main-axone-evaluation-v3.json').read_bytes())
assert p['kind']=='axone_main_evaluation_contract' and p['group_execution_allowed'] and p['maximum_native_workers']==10
assert set(p['bound_condition_ids'])==set(index['bound_condition_ids'])
for r in p['source_records']:
    raw=(s/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    assert len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],r['workspace_path']
out.write_text(json.dumps({'source_closure':closure,'bound_conditions':260,'main_protocol_sources_verified':len(p['source_records'])},sort_keys=True,indent=2)+'\n')
'@
try {
 & $python -I -S -B -c $verify $sdk $RootCommit "$out\source-before.json"
 if($LASTEXITCODE){throw 'Bound source preflight failed before compilation'}
 $state.phase='full_sdk_build';Save-State
 # Direct invocation returns after build/deployment. Do not wait for this
 # controller's own conhost inside its still-open Job; its caller owns closure.
 & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
  -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
  -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
  -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
  -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs $Jobs `
  -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
   'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
   'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj')
 if($LASTEXITCODE){throw 'Bound full SDK build failed'}
 & $python -I -S -B -c $verify $sdk $RootCommit "$out\source-after.json"
 if($LASTEXITCODE){throw 'Bound source postflight failed'}
 if((Get-FileHash -LiteralPath "$out\source-before.json").Hash -ne (Get-FileHash -LiteralPath "$out\source-after.json").Hash){throw 'Source changed during build'}
 $state.full_sdk_compiled=$true;$state.complete=$true;$state.phase='build_complete_actual_p6_pending'
} catch {$state.error=$_.Exception.Message;Save-State;throw}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
