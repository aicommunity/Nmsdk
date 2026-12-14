$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'portable-startup310-path-refusal-receipt-01'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$owner=Join-Path $ctl 'portable-startup310-owner-02\result.json'
if((Get-Item -LiteralPath $owner).Length -gt 1MB){throw 'owner_size_budget'}
$value=([string][IO.File]::ReadAllText($owner))|ConvertFrom-Json
if(-not($value.finished -and -not $value.complete -and $value.owned_job.all_processes_closed -and $value.owned_job.returncode -eq 1)){throw 'path_refusal_not_closed'}
if($value.owned_job.descendants_terminated){throw 'unexpected_forced_closure'}
$paths=[ordered]@{
 'preparation-owner.json'=$owner
 'preparation-verification.json'=(Join-Path $data 'Reviews\portable-startup310-bundle-02\verification.json')
 'preparation-source.json'=(Join-Path $ctl 'portable-startup310-source-02\source.json')
 'preparation-entry.py'=(Join-Path $ctl 'prepare-startup17-bundle-310-02.py')
 'source-tests.log'=(Join-Path $data 'Reviews\portable-startup310-bundle-02\source-tests.log')
 'export-startup310-path-refusal.ps1'=$PSCommandPath
}
$job=Join-Path $data 'Reviews\portable-startup310-bundle-job-02'
foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('limits-after.json','limits-after.json'))){$paths[$pair[0]]=Join-Path $job $pair[1]}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 256KB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'closed_file_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$receipt=[ordered]@{kind='axone_startup310_long_path_preparation_refusal';files=$rows;total_bytes=$total;original_refusal_preserved=$true;models_executed=$false;native17_started=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($receipt|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
