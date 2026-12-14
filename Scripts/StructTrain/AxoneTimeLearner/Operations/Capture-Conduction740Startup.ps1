$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control\p8-peer740-aqua3060-01'
$primary='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction740-first-reference-01'
$source='C:\Projects\nmsdk-axone-control\p8-peer740-source-01'
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction740-startup-metadata-01'
if(Test-Path -LiteralPath $destination){throw 'fresh receipt required'}
$observed=@()
foreach($wanted in @(@{pid=7748;ft='134415289060772133'},@{pid=18332;ft='134415289553898288'})){
 $p=Get-Process -Id $wanted.pid -ErrorAction Stop
 $ft=$p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
 if($ft -ne $wanted.ft){throw 'same actual740 actor required'}
 $observed+=@{pid=$p.Id;creation_filetime=$ft;cpu_seconds=$p.CPU;working_set_bytes=$p.WorkingSet64;executable=$p.Path}
}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$from,[string]$relative){
 if((Get-Item -LiteralPath $from).Length -gt 1MB){throw 'bounded startup metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash;$to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null;Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $from).Hash -ne $hash -or (Get-FileHash -LiteralPath $to).Hash -ne $hash){throw 'immutable exact copy'}
}
foreach($name in @('request.json','owned-process.json','limits-before-exec.json')){
 Exact (Join-Path $control ('owned-job/'+$name)) ('controller/'+$name)
 Exact (Join-Path $primary ('native-gate/process/'+$name)) ('native/'+$name)
}
foreach($name in @('first-native-claim.json','gate-specification.json','preflight.json')){Exact (Join-Path $primary $name) $name}
foreach($name in @('source.json','protocol.json','source-packet-verification.json')){Exact (Join-Path $source $name) ('source/'+$name)}
[IO.File]::WriteAllText((Join-Path $destination 'live-actors.json'),(@{utc=[DateTime]::UtcNow.ToString('o');
 actors=$observed;live_now=$true;whole_execution_complete=$false;baseline_numerical_equivalence_attested=$false;
 causal_localization_attested=$false;full_P8_accepted=$false}|ConvertTo-Json -Depth 4),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
$total=0L;foreach($row in $rows){$total+=$row.bytes}
if($rows.Count -gt 400 -or $total -gt 4MB){throw 'bounded receipt transport'}
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{files=$rows.Count;bytes=$total;execution_complete=$false;causal_localization_attested=$false}|ConvertTo-Json -Compress
