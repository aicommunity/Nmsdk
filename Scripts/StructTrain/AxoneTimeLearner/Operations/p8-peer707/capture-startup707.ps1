$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$primary='E:\Nmsdk-AxoneTimeLearner-Data\Cohorts\p8-frozen-evaluation705-aqua3060-01\p8-evaluation705-n15-span480-r01-seq-01'
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-evaluation707-startup-01'
if(Test-Path -LiteralPath $destination){throw 'fresh snapshot required'}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$relative){
 $from=Join-Path $primary $relative
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'technical metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash
 $to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $to).Hash -ne $hash -or (Get-FileHash -LiteralPath $from).Hash -ne $hash){throw 'exact immutable metadata'}
}
foreach($name in @('runtime.json','accepted-admission.json','first-native-claim.json','gate-specification.json','resource-preflight.json','wrapper-resource-preflight.json','parent-archive-preflight.json')){Exact $name}
foreach($scope in @('owned-job','native-gate/process')){
 foreach($name in @('request.json','owned-process.json','limits-before-exec.json')){Exact ($scope+'/'+$name)}
}
foreach($name in @('source.json','protocol.json','source-packet-verification.json')){Exact ('execution-context/'+$name)}
$actors=@()
foreach($row in @(@{scope='owned-job';pid=14672;ft='134415157859463237'},@{scope='native-gate/process';pid=8272;ft='134415158206841301'})){
 $identity=Get-Content -Raw -LiteralPath (Join-Path $primary ($row.scope+'/owned-process.json'))|ConvertFrom-Json
 $process=Get-Process -Id $row.pid -ErrorAction Stop
 $ft=$process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
 if($identity.pid -ne $row.pid -or $identity.creation_filetime -ne $row.ft -or $ft -ne $row.ft){throw 'actual original process identity required'}
 $actors+=@{scope=$row.scope;pid=$process.Id;creation_filetime=$ft;cpu_seconds=$process.CPU;job=$identity.job_name;live_now=$true}
}
[IO.File]::WriteAllText((Join-Path $destination 'observed-running.json'),(@{utc=[DateTime]::UtcNow.ToString('o');actors=$actors;scientific_completion_attested=$false;loaded_runtime_provenance_attested=$false;fresh_kernel_Job_membership_audit_still_required=$true;capture_ready_present=(Test-Path (Join-Path $primary 'native-gate/process/capture-ready.json'));capture_ack_present=(Test-Path (Join-Path $primary 'native-gate/process/capture-ack.json'))}|ConvertTo-Json -Depth 7),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;actors=$actors;models_executed_by_capture=$false}|ConvertTo-Json -Depth 6
