[CmdletBinding()]
param([ValidateRange(1,99)][int]$Attempt=1)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base='C:\Projects\nmsdk-axone-control\metadata-185-'+$Attempt.ToString('00')
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $base 'Run-AxoneMetadataWorker.py'
$contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-02\contract.json'
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--contract',('"'+$contract+'"'),'--attempt-number',$Attempt.ToString())
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru `
 -RedirectStandardOutput (Join-Path $base 'stdout.log') -RedirectStandardError (Join-Path $base 'stderr.log')
exit $process.ExitCode
