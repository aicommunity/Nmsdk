$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$c='C:\Projects\nmsdk-axone-control';$d='E:\Nmsdk-AxoneTimeLearner-Data'
$destination=Join-Path $d 'Reviews/p8-conduction740743-closed-metadata-01'
if(Test-Path -LiteralPath $destination){throw 'fresh receipt required'}
foreach($stage in @(740,743)){
 $owner=[IO.File]::ReadAllText((Join-Path $c ('p8-peer'+$stage+'-aqua3060-01/owner.json')))|ConvertFrom-Json
 if(!$owner.all_processes_closed -or $owner.descendants_terminated -or $owner.validity -ne 'valid'){throw 'closed exact jobs required'}
 if(($stage -eq 740 -and $owner.returncode -ne 1) -or ($stage -eq 743 -and $owner.returncode -ne 0)){throw 'preserve negative740 and positive743'}
}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$from,[string]$relative){
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'bounded metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash;$to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null;Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $from).Hash -ne $hash -or (Get-FileHash -LiteralPath $to).Hash -ne $hash){throw 'immutable bytes'}
}
foreach($stage in @(740,743)){
 foreach($name in @('owner.json','verification.json','outer-membership-query.json','owned-job/request.json','owned-job/owned-process.json',
  'owned-job/result.json','owned-job/limits-before-exec.json','owned-job/limits-after.json')){
  Exact (Join-Path $c ('p8-peer'+$stage+'-aqua3060-01/'+$name)) ($stage.ToString()+'/'+$name)
 }
 foreach($name in @('source.json','protocol.json','source-packet-verification.json')){
  Exact (Join-Path $c ('p8-peer'+$stage+'-source-01/'+$name)) ($stage.ToString()+'/source/'+$name)
 }
}
$primary=Join-Path $d 'Reviews/p8-conduction740-first-reference-01'
foreach($name in @('result.json','native.xml','process/result.json','process/owned-process.json','process/request.json',
 'process/limits-before-exec.json','process/limits-after.json','process/capture-ready.json','process/capture-ack.json','process/loaded-files.json','process/stdout.log')){
 Exact (Join-Path $primary ('native-gate/'+$name)) ('740/native-gate/'+$name)
}
foreach($name in @('comparison.json','closed-primary-inventory.json')){
 Exact (Join-Path $d ('Reviews/p8-conduction743-retained-reading-01/'+$name)) ('743/'+$name)
}
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$total=0L;foreach($row in $rows){$total+=$row.bytes};if($total -gt 4MB){throw 'bounded transport'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;bytes=$total;whole_D1_accepted=$false}|ConvertTo-Json -Compress