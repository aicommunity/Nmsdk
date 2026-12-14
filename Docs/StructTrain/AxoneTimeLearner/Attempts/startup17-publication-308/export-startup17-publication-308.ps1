$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'startup17-publication308-receipt-01'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$ownerPath=Join-Path $ctl 'startup17-publication308-owner-01\result.json'
if((Get-Item -LiteralPath $ownerPath).Length -gt 1MB){throw 'owner_size_budget'}
$owner=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json;$job=$owner.owned_job
if(-not($owner.finished -and $owner.complete -and $job.all_processes_closed -and $job.execution -eq 'completed' -and $job.validity -eq 'valid' -and $job.returncode -eq 0) -or $job.descendants_terminated){throw 'publication_not_naturally_closed'}
$paths=[ordered]@{
 'source.json'=(Join-Path $ctl 'startup17-publication308-source-01\source.json')
 'publication.json'=(Join-Path $ctl 'startup17-publication308-source-01\publication.json')
 'owner.json'=$ownerPath
 'verification.json'=(Join-Path $data 'Reviews\startup17-publication308-01\verification.json')
 'diagnostic-contract.json'=(Join-Path $data 'Reviews\startup17-publication308-01\diagnostic-contract.json')
 'export-startup17-publication-308.ps1'=$PSCommandPath
}
foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('limits-after.json','limits-after.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
 $paths[$pair[0]]=Join-Path $data ('Reviews\startup17-publication308-job-01\'+$pair[1])
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 256KB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_startup17_exact_publication_receipt';files=$rows;total_bytes=$total;published_bin='575f8e3dc57c6cbb7395b07e95e262b3cfa03c93';publication_admitted=$true;native17_executed=$false;models_executed=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
