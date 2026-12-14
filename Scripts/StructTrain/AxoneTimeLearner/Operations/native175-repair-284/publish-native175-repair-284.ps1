$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'native175-repair284-publication-01'
$ownerPaths=@('native175-repair284-inspection-owner-01\result.json','native175-repair284-physics-owner-01\result.json')
foreach($relative in $ownerPaths){
 $path=Join-Path $ctl $relative
 if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'oversize owner'}
 $v=[IO.File]::ReadAllText($path)|ConvertFrom-Json
 if(-not($v.finished -and $v.complete -and $v.owned_job.all_processes_closed) -or $v.owned_job.returncode -ne 0 -or $v.owned_job.descendants_terminated){throw 'owner not accepted'}
}
if(Test-Path -LiteralPath $out){throw 'publication already exists'}
$null=New-Item -ItemType Directory -Path $out
$entries=@(
 @('metadata-source.json',(Join-Path $ctl 'native175-repair284-source-01\source.json')),
 @('metadata-owner.json',(Join-Path $ctl 'native175-repair284-inspection-owner-01\result.json')),
 @('metadata-verification.json',(Join-Path $data 'Reviews\native175-repair284-inspection-01\verification.json')),
 @('metadata-job.json',(Join-Path $data 'Reviews\native175-repair284-inspection-job-01\result.json')),
 @('physics-source.json',(Join-Path $ctl 'native175-repair284-physics-source-01\source.json')),
 @('physics-owner.json',(Join-Path $ctl 'native175-repair284-physics-owner-01\result.json')),
 @('physics-verification.json',(Join-Path $data 'Reviews\native175-repair284-physics-01\verification.json')),
 @('physics-job.json',(Join-Path $data 'Reviews\native175-repair284-physics-job-01\result.json'))
)
$rows=@()
foreach($entry in $entries){
 $source=$entry[1]
 $item=Get-Item -LiteralPath $source
 if($item.Length -le 0 -or $item.Length -gt 1MB){throw 'invalid receipt size'}
 $hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 $target=Join-Path $out $entry[0]
 $stream=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$raw=[IO.File]::ReadAllBytes($source);$stream.Write($raw,0,$raw.Length)}finally{$stream.Dispose()}
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'copy hash mismatch'}
 $rows += [ordered]@{name=$entry[0];source=$source;bytes=$item.Length;sha256=$hash}
}
$manifest=[ordered]@{kind='axone_native175_repair284_transport_manifest';observed_utc=[DateTime]::UtcNow.ToString('o');files=$rows}
$path=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($path,($manifest|ConvertTo-Json -Depth 5)+[char]10,[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;bytes=($rows|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
