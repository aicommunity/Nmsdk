$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control\p8-peer734-aqua3060-01'
$build='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction734-build-01'
$source='C:\Projects\nmsdk-axone-control\p8-peer734-source-01'
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction734-closed-metadata-01'
if(Test-Path -LiteralPath $destination){throw 'fresh receipt required'}
$owner=[IO.File]::ReadAllText((Join-Path $control 'owner.json'))|ConvertFrom-Json
if($owner.returncode -ne 1 -or $owner.execution -ne 'process_error' -or $owner.validity -ne 'valid' -or
 !$owner.all_processes_closed -or $owner.descendants_terminated -or
 $owner.process_times.creation_filetime -ne '134415263840627108'){throw 'exact closed negative734 required'}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$from,[string]$relative){
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'bounded technical metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash;$to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $from).Hash -ne $hash -or (Get-FileHash -LiteralPath $to).Hash -ne $hash){throw 'immutable exact copy'}
}
foreach($name in @('owner.json','verification.json','outer-membership-query.json','user-owned-Git-bootstrap.json',
 'owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json','owned-job/limits-after.json',
 'owned-job/result.json','owned-job/stdout.log','owned-job/stderr.log')){Exact (Join-Path $control $name) $name}
foreach($name in @('build-plan.json','compile-conduction.rsp','conduction-compile-result.json','conduction-object.json',
 'conduction-dependencies.json','conduction-consumed-headers.json','consumed-header-inputs.json','materialized-source.json',
 'retained-source-inputs.json','link-inputs.rsp','link-result.json','linked-executable.json','linked-inventory.json',
 'linked-tests-result.json','linked-tests.stdout.log','compiler-auxiliary-lifecycle.json','verification.json')){
 Exact (Join-Path $build $name) ('build/'+$name)
}
foreach($name in @('source.json','protocol.json','source-packet-verification.json','owned_compiler_completion.py')){
 Exact (Join-Path $source $name) ('source/'+$name)
}
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$total=0L;foreach($row in $rows){$total+=$row.bytes}
if($rows.Count -gt 400 -or $total -gt 4MB){throw 'bounded receipt transport'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;bytes=$total;original734_complete=$false;new_compilation=$false}|ConvertTo-Json -Compress
