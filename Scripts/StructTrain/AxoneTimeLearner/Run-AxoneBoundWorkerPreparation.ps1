[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared AX worker required'}
$root='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
$branch='work/axone_timelearner/217-bound-p6-peer-preparation'
$out='C:\Projects\nmsdk-axone-control\bound-worker-preparation-217-02'
if(Test-Path -LiteralPath $out){throw 'Fresh bound preparation owner required'}
New-Item -ItemType Directory -Path $out|Out-Null
$state=[ordered]@{kind='axone_bound_worker_preparation';computer=$env:COMPUTERNAME;root_commit=$root;finished=$false;complete=$false;models_executed=$false;phase='new_source_copy';error=$null}
function Save-Preparation {[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-Preparation
try {
 & (Join-Path $PSScriptRoot 'Initialize-AxoneWindowsWorkerSource.ps1') -RootCommit $root -SourceBranch $branch -Attempt '03' -FrozenSdk *>&1 | Out-File -LiteralPath (Join-Path $out 'source.log') -Encoding utf8
 $path=Join-Path $env:LOCALAPPDATA 'Nmsdk-AxoneTimeLearner\Bootstrap\source-copy-03\result.json'
 $source=[IO.File]::ReadAllText($path)|ConvertFrom-Json
 if(!$source.finished -or !$source.source_complete -or $source.error -or $source.root_commit -ne $root -or $source.destination -ne 'C:\Projects\nmsdk-axone-sdks\0af2f8e0'){throw 'Exact new SDK0af source copy not complete'}
 $git='C:\Program Files\Git\cmd\git.exe'
 $head=(& $git -C $source.destination rev-parse HEAD).Trim()
 if($LASTEXITCODE -or $head -ne $root){throw 'Actual new SDK HEAD differs'}
 $state.phase='runtime_stage';Save-Preparation
 & (Join-Path $PSScriptRoot 'Stage-AxoneBoundWorkerRuntime.ps1') -RootCommit $root -SourceAttempt '03' -Attempt '02' *>&1 | Out-File -LiteralPath (Join-Path $out 'runtime.log') -Encoding utf8
 $path=Join-Path $env:LOCALAPPDATA 'Nmsdk-AxoneTimeLearner\RuntimeStage\0af2f8e0-02\result.json'
 $actual=[IO.File]::ReadAllText($path)|ConvertFrom-Json
 if(!$actual.finished -or !$actual.complete -or $actual.error -or $actual.consolidation_error -or $actual.compiled_root_commit -ne $root){throw 'Exact new runtime stage not complete'}
 $state.complete=$true;$state.phase='prepared_metadata_and_numerical_admission_pending'
} catch {$state.error=$_.Exception.ToString()}
$state.finished=$true;Save-Preparation
if(!$state.complete){exit 1}
