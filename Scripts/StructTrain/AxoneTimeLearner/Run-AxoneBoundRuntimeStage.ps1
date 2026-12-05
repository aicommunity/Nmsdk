[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$out='C:\Projects\nmsdk-axone-control\bound-runtime-stage-217-01'
if(Test-Path -LiteralPath $out){throw 'Fresh runtime stage owner required'}
New-Item -ItemType Directory -Path $out|Out-Null
$state=[ordered]@{kind='axone_bound_worker_runtime_stage_owner';computer=$env:COMPUTERNAME;finished=$false;complete=$false;models_executed=$false;error=$null}
try {
 & (Join-Path $PSScriptRoot 'Stage-AxoneBoundWorkerRuntime.ps1') -RootCommit '0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e' -SourceAttempt '02' -Attempt '01' *>&1 | Out-File -LiteralPath (Join-Path $out 'stage.log') -Encoding utf8
 $state.stage_returncode=$LASTEXITCODE
 $path=Join-Path $env:LOCALAPPDATA 'Nmsdk-AxoneTimeLearner\RuntimeStage\0af2f8e0-01\result.json'
 $actual=[IO.File]::ReadAllText($path)|ConvertFrom-Json
 if(!$actual.finished -or !$actual.complete -or $actual.error -or $actual.consolidation_error){throw 'Actual runtime stage not complete'}
 $state.complete=$true
} catch {$state.error=$_.Exception.ToString()}
$state.finished=$true
[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
if(!$state.complete){exit 1}
