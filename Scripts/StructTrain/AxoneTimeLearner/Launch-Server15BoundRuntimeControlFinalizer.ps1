[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Archive authority .15 required'}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$entry=Join-Path $PSScriptRoot 'Finalize-Server15BoundRuntimeControl.py'
$adapter=Join-Path $PSScriptRoot 'Seal-Server15Attempt.py'
$out='C:\Projects\nmsdk-axone-control\bound-runtime-control-219-finalizer-01'
foreach($name in @('stdout.log','stderr.log','process-result.json')){if(Test-Path -LiteralPath (Join-Path $PSScriptRoot $name)){throw 'Fresh finalizer owner logs required'}}
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--archive-adapter',('"'+$adapter+'"'),'--output',('"'+$out+'"'))
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'stderr.log')
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'process-result.json'),('{"returncode":'+$process.ExitCode+'}'))
exit $process.ExitCode
