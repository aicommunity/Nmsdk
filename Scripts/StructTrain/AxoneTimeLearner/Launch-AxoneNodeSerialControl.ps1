[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base='C:\Projects\nmsdk-axone-control\node-serial-control-186-01'
$node=$env:COMPUTERNAME.ToUpperInvariant()
if($node -eq 'MINIPC'){$tag='n08'}elseif($node -eq 'RYZEN7-5825U'){$tag='n14'}else{throw 'undeclared AX node'}
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $base 'Run-AxoneNodeSerialControl.py'
$contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\node-serial-control-186-01\'+$tag+'.json'
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--contract',('"'+$contract+'"'))
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru `
 -RedirectStandardOutput (Join-Path $base 'stdout.log') -RedirectStandardError (Join-Path $base 'stderr.log')
exit $process.ExitCode
