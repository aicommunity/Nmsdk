$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control\p8-peer737-aqua3060-01'
$build='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction737-runtime-candidate-01'
$source='C:\Projects\nmsdk-axone-control\p8-peer737-source-01'
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction737-closed-metadata-01'
if(Test-Path -LiteralPath $destination){throw 'fresh receipt required'}
$owner=[IO.File]::ReadAllText((Join-Path $control 'owner.json'))|ConvertFrom-Json
if($owner.returncode -ne 0 -or $owner.execution -ne 'completed' -or $owner.validity -ne 'valid' -or
 !$owner.all_processes_closed -or $owner.descendants_terminated -or
 $owner.process_times.creation_filetime -ne '134415278965474998'){throw 'exact closed positive737 required'}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$from,[string]$relative){
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'bounded technical metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash;$to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null;Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $from).Hash -ne $hash -or (Get-FileHash -LiteralPath $to).Hash -ne $hash){throw 'immutable exact copy'}
}
foreach($name in @('owner.json','verification.json','outer-membership-query.json','user-owned-Git-bootstrap.json',
 'owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json','owned-job/limits-after.json',
 'owned-job/result.json','owned-job/stdout.log','owned-job/stderr.log')){Exact (Join-Path $control $name) $name}
Exact (Join-Path $build 'runtime.json') 'runtime.json'
foreach($name in @('gate-specification.json','protected-payload.json','preflight.json','verification.json')){
 Exact (Join-Path $build $name) ('build/'+$name)
}
foreach($name in @('source.json','protocol.json','source-packet-verification.json')){Exact (Join-Path $source $name) ('source/'+$name)}
foreach($name in @('result.json','native.xml','process/request.json','process/owned-process.json','process/limits-before-exec.json',
 'process/limits-after.json','process/result.json','process/capture-ready.json','process/capture-ack.json','process/loaded-files.json',
 'process/boundary-loaded-files.json','process/partial-loaded-files.json','process/module-observation-errors.json','process/stdout.log','process/stderr.log')){
 Exact (Join-Path $build ('native-gate/'+$name)) ('native-gate/'+$name)
}
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$total=0L;foreach($row in $rows){$total+=$row.bytes}
if($rows.Count -gt 400 -or $total -gt 4MB){throw 'bounded receipt transport'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;bytes=$total;original734_complete=$false;pure_decoder737_complete=$true}|ConvertTo-Json -Compress
