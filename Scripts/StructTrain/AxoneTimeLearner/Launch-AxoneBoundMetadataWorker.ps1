[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared AX worker required'}
$proof='C:\Projects\nmsdk-axone-control\bound-worker-preparation-217-02\result.json'
$actual=[IO.File]::ReadAllText($proof)|ConvertFrom-Json
if(!$actual.complete -or !$actual.finished -or $actual.error -or $actual.root_commit -ne '0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'){throw 'Completed exact SDK0af preparation required'}
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $PSScriptRoot 'Run-AxoneBoundMetadataWorker.py'
$contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-bound-217-01\contract.json'
foreach($name in @('stdout.log','stderr.log','process-result.json')){if(Test-Path -LiteralPath (Join-Path $PSScriptRoot $name)){throw 'Fresh metadata owner logs required'}}
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--contract',('"'+$contract+'"'))
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'stderr.log')
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'process-result.json'),('{"returncode":'+$process.ExitCode+'}'))
exit $process.ExitCode
