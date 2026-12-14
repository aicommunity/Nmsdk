$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$destination='C:\Projects\nmsdk-axone-control\p8-activity722723-startup-01'
if(Test-Path -LiteralPath $destination){throw 'fresh startup metadata snapshot required'}
New-Item -ItemType Directory -Path $destination|Out-Null
$actors=@()
foreach($case in @(@{stage=722;method='plastic'},@{stage=723;method='frozen'})){
 $primary='D:\Nmsdk-AxoneTimeLearner-Activity691\production'+$case.stage+'\p8-activity691-n8-span50-r01-uniform-activity-'+$case.method+'-01'
 $prefix=[string]$case.stage
 function Exact([string]$relative){
  $source=Join-Path $primary $relative
  if((Get-Item -LiteralPath $source).Length -gt 1MB){throw 'bounded technical metadata only'}
  $hash=(Get-FileHash -LiteralPath $source).Hash
  $target=Join-Path $destination ($prefix+'/'+$relative)
  New-Item -ItemType Directory -Path (Split-Path $target) -Force|Out-Null
  Copy-Item -LiteralPath $source -Destination $target
  if((Get-FileHash -LiteralPath $source).Hash -ne $hash -or (Get-FileHash -LiteralPath $target).Hash -ne $hash){throw 'immutable metadata snapshot'}
 }
 foreach($relative in @('runtime.json','accepted-admission.json','first-native-claim.json','gate-specification.json',
  'resource-preflight.json','wrapper-resource-preflight.json','case-launch.json','active-capacity-preflight.json')){Exact $relative}
 foreach($scope in @('owned-job','native-gate/process')){
  foreach($name in @('request.json','owned-process.json','limits-before-exec.json')){Exact ($scope+'/'+$name)}
  $identity=Get-Content -Raw -LiteralPath (Join-Path $primary ($scope+'/owned-process.json'))|ConvertFrom-Json
  $process=Get-Process -Id $identity.pid -ErrorAction Stop
  $ft=$process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
  if($ft -ne $identity.creation_filetime){throw 'current original process identity required'}
  $actors+=@{stage=$case.stage;scope=$scope;pid=$process.Id;creation_filetime=$ft;cpu_seconds=$process.CPU;job=$identity.job_name;live_now=$true}
 }
 $source=Get-Content -Raw -LiteralPath (Join-Path $primary 'execution-context/source.json')|ConvertFrom-Json
 foreach($name in @('source.json','protocol.json','source-packet-verification.json')+@($source.files.name)){Exact ('execution-context/'+$name)}
 foreach($number in @(716,717)){foreach($name in @('verification.json','owner.json')){Exact ('qualification'+$number+'/'+$name)}}
}
$observation=@{utc=[DateTime]::UtcNow.ToString('o');actors=$actors;scientific_completion_attested=$false;loaded_runtime_provenance_attested=$false;fresh_kernel_Job_membership_audit_still_required=$true}
[IO.File]::WriteAllText((Join-Path $destination 'observed-running.json'),($observation|ConvertTo-Json -Depth 7),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$totalBytes=0L;foreach($row in $rows){$totalBytes+=$row.bytes}
if($rows.Count -gt 400 -or $totalBytes -gt 4MB){throw 'bounded transport receipt'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;actors=$actors;models_executed_by_capture=$false}|ConvertTo-Json -Depth 7
