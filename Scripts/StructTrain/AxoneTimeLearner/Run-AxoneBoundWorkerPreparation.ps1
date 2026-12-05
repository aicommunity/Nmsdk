[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared AX worker required'}
$root='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
$branch='work/axone_timelearner/217-bound-p6-peer-preparation'
& (Join-Path $PSScriptRoot 'Initialize-AxoneWindowsWorkerSource.ps1') -RootCommit $root -SourceBranch $branch -Attempt '02' -FrozenSdk
if($LASTEXITCODE){exit $LASTEXITCODE}
& (Join-Path $PSScriptRoot 'Stage-AxoneBoundWorkerRuntime.ps1') -RootCommit $root -SourceAttempt '02' -Attempt '01'
if($LASTEXITCODE){exit $LASTEXITCODE}
