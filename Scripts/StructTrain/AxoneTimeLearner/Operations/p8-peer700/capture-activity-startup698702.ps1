$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$c='C:\Projects\nmsdk-axone-control'
$b='E:\Nmsdk-AxoneTimeLearner-Data\Cohorts\p8-activity691-aqua3060-01'
$d='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-activity698702-startup-01'
if(Test-Path -LiteralPath $d){throw 'fresh snapshot required'}
New-Item -ItemType Directory -Path $d|Out-Null
$actors=@();$late=@()
function Exact([string]$from,[string]$name){
 $to=Join-Path $d $name
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'bounded metadata only'}
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null
 $hash=(Get-FileHash -LiteralPath $from).Hash
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $to).Hash -ne $hash -or (Get-FileHash -LiteralPath $from).Hash -ne $hash){throw 'exact immutable metadata'}
}
function Observe([string]$directory,[string]$label){
 $v=[IO.File]::ReadAllText((Join-Path $directory 'owned-process.json'))|ConvertFrom-Json
 $p=Get-Process -Id $v.pid -ErrorAction Stop
 $ft=$p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
 if($ft -ne $v.creation_filetime){throw 'current exact actor required'}
 $script:actors+=@{label=$label;pid=$p.Id;creation_filetime=$ft;cpu_seconds=$p.CPU;job=$v.job_name;live_now=$true}
}
foreach($method in @('plastic','frozen')){
 $case=Join-Path $b ('p8-activity691-n15-span25-r01-uniform-activity-'+$method+'-01')
 foreach($n in @('accepted-admission.json','runtime.json','case-launch.json','first-native-claim.json','gate-specification.json','resource-preflight.json','wrapper-resource-preflight.json','inputs/runtime-case.json')){Exact (Join-Path $case $n) ('cases/'+$method+'/'+$n)}
 foreach($scope in @('owned-job','native-gate/process','execution-context')){
  $names=if($scope -eq 'execution-context'){@('source.json','protocol.json','source-packet-verification.json')}else{@('owned-process.json','request.json','limits-before-exec.json')}
  foreach($n in $names){Exact (Join-Path $case ($scope+'/'+$n)) ('cases/'+$method+'/'+$scope+'/'+$n)}
 }
 Observe (Join-Path $case 'owned-job') ($method+'-owner')
 Observe (Join-Path $case 'native-gate/process') ($method+'-Native')
 $late+=@{method=$method;capture_ready_present=(Test-Path (Join-Path $case 'native-gate/process/capture-ready.json'));capture_ack_present=(Test-Path (Join-Path $case 'native-gate/process/capture-ack.json'));loaded_runtime_provenance_attested=$false}
}
foreach($stage in @(701,702)){
 $run=Join-Path $c ('p8-peer'+$stage+'-aqua3060-01')
 $src=Join-Path $c ('p8-peer'+$stage+'-source-01')
 foreach($n in @('source.json','protocol.json','source-packet-verification.json')){Exact (Join-Path $src $n) ('support/'+$stage+'/'+$n)}
 $preflight=if($stage -eq 701){'publisher-preflight.json'}else{'reader-preflight.json'}
 Exact (Join-Path $run $preflight) ('support/'+$stage+'/'+$preflight)
 foreach($n in @('owned-process.json','request.json','limits-before-exec.json')){Exact (Join-Path $run ('owned-job/'+$n)) ('support/'+$stage+'/owned-job/'+$n)}
 Observe (Join-Path $run 'owned-job') ('support-'+$stage)
}
[IO.File]::WriteAllText((Join-Path $d 'observed-running.json'),(@{utc=[DateTime]::UtcNow.ToString('o');actors=$actors;scientific_completion_attested=$false}|ConvertTo-Json -Depth 6),[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $d 'late-capture-status.json'),(ConvertTo-Json -InputObject $late -Depth 6),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $d -Recurse -File|Sort-Object FullName|ForEach-Object{@{name=$_.FullName.Substring($d.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}})
[IO.File]::WriteAllText((Join-Path $d 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;actors=$actors;late=$late}|ConvertTo-Json -Depth 6
