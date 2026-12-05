[CmdletBinding()]
param([switch]$CapacityProbe,[string]$ProducerRoot,[switch]$ConsolidateOnly)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base='C:\Projects\nmsdk-axone-control\bound-node-group-220-01'
$node=$env:COMPUTERNAME.ToUpperInvariant()
if($node -eq 'MINIPC'){$tag='n08'}elseif($node -eq 'RYZEN7-5825U'){$tag='n14'}else{throw 'undeclared AX node'}
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $base 'Run-AxoneBoundNodeGroupControl.py'
$arguments=@('-I','-S','-B',('"'+$entry+'"'))
if($CapacityProbe){
 if($ConsolidateOnly -or $ProducerRoot -notmatch '^[0-9a-f]{40}$'){throw 'exact producer required for capacity probe'}
 $arguments+=@('--capacity-probe','--producer-root',$ProducerRoot);$label='capacity-'+$ProducerRoot.Substring(0,8)
}else{
 if($ProducerRoot){throw 'producer override forbidden for models'}
 $contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\bound-node-group-220-01\'+$tag+'\group.json'
 $arguments+=@('--contract',('"'+$contract+'"'));$label='execution'
 if($ConsolidateOnly){
  $arguments+='--consolidate-only';$number=1
  while(Test-Path (Join-Path $base ('consolidation-'+$number.ToString('00')+'.stdout.log'))){$number++}
  if($number -gt 99){throw 'consolidation observation limit'};$label='consolidation-'+$number.ToString('00')
 }
}
$stdout=Join-Path $base ($label+'.stdout.log');$stderr=Join-Path $base ($label+'.stderr.log')
if((Test-Path $stdout) -or (Test-Path $stderr)){throw 'fresh AX execution logs required'}
$process=Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru `
 -RedirectStandardOutput $stdout -RedirectStandardError $stderr
exit $process.ExitCode
