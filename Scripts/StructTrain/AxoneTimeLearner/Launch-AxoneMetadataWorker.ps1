[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base='C:\Projects\nmsdk-axone-control\metadata-185-01'
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $base 'Run-AxoneMetadataWorker.py'
$contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-01\contract.json'
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--contract',('"'+$contract+'"'))
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru `
 -RedirectStandardOutput (Join-Path $base 'stdout.log') -RedirectStandardError (Join-Path $base 'stderr.log')
exit $process.ExitCode
