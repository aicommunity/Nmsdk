$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$run=Join-Path $control 'p8-peer703-aqua3060-01'
$source=Join-Path $control 'p8-peer703-source-01'
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-span25-FP703-closed-metadata-01'
$owner=Get-Content -Raw -LiteralPath (Join-Path $run 'owner.json')|ConvertFrom-Json
if(!$owner.process_times.exit_filetime -or [UInt64]$owner.process_times.exit_filetime -le [UInt64]$owner.process_times.creation_filetime){throw 'terminal owner required; never restart the analysis'}
if(Test-Path -LiteralPath $destination){throw 'fresh receipt directory required'}
New-Item -ItemType Directory -Path $destination|Out-Null
function Exact([string]$from,[string]$relative){
 $item=Get-Item -LiteralPath $from
 if($item.Length -gt 1MB){throw 'compact technical metadata only'}
 $hash=(Get-FileHash -LiteralPath $from).Hash
 $to=Join-Path $destination $relative
 New-Item -ItemType Directory -Path (Split-Path $to) -Force|Out-Null
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-FileHash -LiteralPath $to).Hash -ne $hash -or (Get-FileHash -LiteralPath $from).Hash -ne $hash){throw 'metadata changed during copy'}
}
foreach($name in @('verification.json','owner.json')){Exact (Join-Path $run $name) $name}
foreach($name in @('source.json','protocol.json','source-packet-verification.json')){Exact (Join-Path $source $name) ('source/'+$name)}
foreach($name in @('request.json','owned-process.json','limits-before-exec.json','result.json')){Exact (Join-Path $run ('owned-job/'+$name)) ('owned-job/'+$name)}
$rows=@(Get-ChildItem -LiteralPath $destination -Recurse -File|Sort-Object FullName|ForEach-Object{
 @{name=$_.FullName.Substring($destination.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
})
[IO.File]::WriteAllText((Join-Path $destination 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{technical_receipt_files=$rows.Count;destination=$destination;scientific_materials_copied=$false;models_executed=$false}|ConvertTo-Json -Compress
