[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tags=@{AQUA3060='n15';MINIPC='n08';'RYZEN7-5825U'='n14'}
if(!$tags.ContainsKey($env:COMPUTERNAME)){throw 'Declared AX executor required'}
$tag=$tags[$env:COMPUTERNAME]
$python=if($tag -eq 'n15'){'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'}else{'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'}
$exchange=if($tag -eq 'n15'){'E:\Nmsdk-AxoneTimeLearner-Exchange'}else{'Y:\Nmsdk-AxoneTimeLearner-Exchange'}
$contract=Join-Path $exchange ('Control\bound-runtime-control-219-01\'+$tag+'.json')
$entry=Join-Path $PSScriptRoot 'Run-AxoneBoundRuntimeControl.py'
foreach($name in @('stdout.log','stderr.log','process-result.json')){if(Test-Path -LiteralPath (Join-Path $PSScriptRoot $name)){throw 'Fresh bound physical control owner required'}}
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--contract',('"'+$contract+'"'))
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'stderr.log')
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'process-result.json'),('{"returncode":'+$process.ExitCode+'}'))
exit $process.ExitCode
