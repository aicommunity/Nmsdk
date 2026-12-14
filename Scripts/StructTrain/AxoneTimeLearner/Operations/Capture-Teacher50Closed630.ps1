$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$destination=Join-Path $data 'Reviews/p8-teacher50-closed630-metadata-01'
if(Test-Path -LiteralPath $destination){throw 'fresh receipt required'}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$source,[string]$relative){
 if((Get-Item -LiteralPath $source).Length -gt 1MB){throw 'bounded technical metadata only'}
 $hash=(Get-FileHash -LiteralPath $source).Hash;$target=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $target) -Force|Out-Null
 Copy-Item -LiteralPath $source -Destination $target
 if((Get-FileHash -LiteralPath $source).Hash -ne $hash -or (Get-FileHash -LiteralPath $target).Hash -ne $hash){throw 'immutable exact copy'}
}
foreach($method in @('plastic','frozen')){
 $attempt='p8-local596-n8-span50-r01-hetero-teacher-'+$method+'-01'
 $primary=Join-Path $data ('NativeChecks/'+$attempt)
 $reading=Join-Path $data ('Reviews/p8-full-cohort630-reading-01/'+$attempt)
 foreach($name in @('owner.json','result.json','case-publication.json','closed-controller.json','origin-module-reading.json',
  'owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json','owned-job/limits-after.json','owned-job/result.json',
  'native-gate/result.json','native-gate/process/request.json','native-gate/process/owned-process.json',
  'native-gate/process/limits-before-exec.json','native-gate/process/limits-after.json','native-gate/process/result.json',
  'native-gate/process/capture-ready.json','native-gate/process/capture-ack.json')){Exact (Join-Path $primary $name) ($method+'/archive/'+$name)}
 foreach($name in @('case-reader-result.json','closed-archive-status.json','independent-whole-TrainCal-reading.json')){
  Exact (Join-Path $reading $name) ($method+'/reading/'+$name)
 }
 Exact (Join-Path $data ('Seals/'+$attempt+'/pointer.archive.json')) ($method+'/pointer.archive.json')
}
$reader='C:\Projects\nmsdk-axone-control\p8-peer630-aqua3060-01'
foreach($name in @('request.json','owned-process.json','limits-before-exec.json')){Exact (Join-Path $reader ('owned-job/'+$name)) ('reader630/'+$name)}
$process=Get-Process -Id 5496 -ErrorAction Stop
$ft=$process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
if($ft -ne '134414859104468661'){throw 'specific original reader still live'}
[IO.File]::WriteAllText((Join-Path $destination 'reader630-observed-running.json'),(@{
 utc=[DateTime]::UtcNow.ToString('o');pid=$process.Id;creation_filetime=$ft;cpu_seconds=$process.CPU;
 live_now=$true;whole_cohort_complete=$false;two_case_readings_available=$true;
 scientific_Train_success_attested=$false;independent_Test_attested=$false}|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$total=0L;foreach($row in $rows){$total+=$row.bytes}
if($rows.Count -gt 400 -or $total -gt 4MB){throw 'bounded receipt transport'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;bytes=$total;scientific_Train_success_attested=$false}|ConvertTo-Json -Compress
