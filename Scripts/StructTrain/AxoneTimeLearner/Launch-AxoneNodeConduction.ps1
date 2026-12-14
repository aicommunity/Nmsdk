[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^p1-node-b[0-9]{3}$')][string]$GroupId,[switch]$ConsolidateOnly)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base=$PSScriptRoot
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$dispatch='Y:\Nmsdk-AxoneTimeLearner-Data\Dispatch\P1\node-envelope-v1\'+$GroupId+'\group.json'
$entry=Join-Path $base 'Run-AxoneNodeConductionGroup.py'
$arguments=@('-I','-S','-B',('"'+$entry+'"'),'--dispatch',('"'+$dispatch+'"'))
$label=$GroupId
if($ConsolidateOnly){
 $arguments+='--consolidate-only';$n=1
 while(Test-Path (Join-Path $base ($GroupId+'-consolidation-'+$n.ToString('00')+'.stdout.log'))){$n++}
 if($n -gt 99){throw 'consolidation observation limit'};$label=$GroupId+'-consolidation-'+$n.ToString('00')
}
$stdout=Join-Path $base ($label+'.stdout.log');$stderr=Join-Path $base ($label+'.stderr.log')
if((Test-Path $stdout) -or (Test-Path $stderr)){throw 'fresh P1 logs required; no model retry'}
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru `
 -RedirectStandardOutput $stdout -RedirectStandardError $stderr
exit $process.ExitCode
