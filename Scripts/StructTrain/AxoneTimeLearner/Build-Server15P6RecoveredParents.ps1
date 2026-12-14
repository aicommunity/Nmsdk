[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
 [Parameter(Mandatory=$true)][ValidateSet('Prepare','Build')][string]$Stage
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$env:PATH=(Split-Path $git)+';'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$short=$RootCommit.Substring(0,8);$branch='work/axone_timelearner/181-p6-recovered-parents'
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$setup="$data\Setup\prepare-$short-01"
$buildEvidence="$data\Builds\build-$short-01"
$out="$control\p6-recovered-$($Stage.ToLowerInvariant())-$short-01"
if(Test-Path -LiteralPath $out){throw 'Fresh stage evidence required'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_recovered_p6_sdk_stage';schema_version=1;stage=$Stage;root_commit=$RootCommit;
 finished=$false;complete=$false;full_sdk_compiled=$false;models_executed=$false;native_admission_executed=$false;
 jobs=2;started_utc=[DateTime]::UtcNow.ToString('o');phase='preflight';error=$null}
function Save-State {[IO.File]::WriteAllText("$out\state.json",($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
$verify=@'
import hashlib,json,pathlib,sys
s=pathlib.Path(sys.argv[1]);root=sys.argv[2];out=pathlib.Path(sys.argv[3]);sys.path.insert(0,str(s))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
closure=source_closure(s)
assert closure['root']['head']==root and all(v['status']=='' for v in closure.values())
p=json.loads((s/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-axone-evaluation-admission-v4.json').read_bytes())
assert p['kind']=='axone_main_evaluation_admission_v4_contract' and p['protocol_id']=='P6-main-axone-evaluation-admission-v9'
assert len(p['expected_test_ids'])==17 and len(set(p['expected_test_ids']))==17
for r in p['source_records']:
 raw=(s/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
 assert len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],r['workspace_path']
out.write_text(json.dumps(dict(source_closure=closure,declared_source_records=len(p['source_records']),cpp_tests_declared_not_run=17),indent=2)+'\n')
'@
try {
 if($Stage -eq 'Prepare'){
  foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw "Fresh SDK namespace required: $path"}}
  $initializer="$control\p4-frozen-reader-queue-source-01\source\Scripts\StructTrain\AxoneTimeLearner\Initialize-Server15-reference-v4.ps1"
  if((Get-FileHash -LiteralPath $initializer).Hash.ToLowerInvariant() -ne '5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'){throw 'Initializer changed'}
  $state.phase='preparing_isolated_sdk';Save-State
  & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
   -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\41f4f1c4'
  if($LASTEXITCODE){throw 'Recovered P6 SDK preparation failed'}
  & $python -I -S -B -c $verify $sdk $RootCommit "$out\source-after.json"
  if($LASTEXITCODE){throw 'Exact isolated SDK source verification failed'}
 } else {
  $prepared=Get-Content -LiteralPath "$control\p6-recovered-prepare-$short-01\state.json" -Raw|ConvertFrom-Json
  if(!$prepared.finished -or !$prepared.complete -or $prepared.root_commit -ne $RootCommit){throw 'Successful exact SDK preparation required'}
  foreach($path in @($build,$runtime,$buildEvidence)){if(Test-Path -LiteralPath $path){throw "Fresh build namespace required: $path"}}
  & $python -I -S -B -c $verify $sdk $RootCommit "$out\source-before.json"
  if($LASTEXITCODE){throw 'Exact pre-build source verification failed'}
  $state.phase='building_isolated_sdk';Save-State
  & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
   -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
   -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
   -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
   -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 2 `
   -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
    'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
    'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj')
  if($LASTEXITCODE){throw 'Recovered P6 SDK build failed'}
  & $python -I -S -B -c $verify $sdk $RootCommit "$out\source-after.json"
  if($LASTEXITCODE){throw 'Exact post-build source verification failed'}
  if((Get-FileHash -LiteralPath "$out\source-before.json").Hash -ne (Get-FileHash -LiteralPath "$out\source-after.json").Hash){throw 'Source closure changed during build'}
  $state.full_sdk_compiled=$true
 }
 $state.complete=$true;$state.phase='stage_complete_native_admission_pending'
} catch {$state.error=$_.Exception.Message;Save-State;throw}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
