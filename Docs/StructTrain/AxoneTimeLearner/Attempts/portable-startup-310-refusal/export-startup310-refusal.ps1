$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'portable-startup310-refusal-receipt-01';if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$oldPath=Join-Path $ctl 'portable-startup310-owner-01\result.json'
$sizePath=Join-Path $ctl 'portable-startup310-size-owner-01\result.json'
foreach($path in @($oldPath,$sizePath)){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'owner_size_budget'}}
$old=[IO.File]::ReadAllText($oldPath)|ConvertFrom-Json;$size=[IO.File]::ReadAllText($sizePath)|ConvertFrom-Json
if(-not($old.finished -and -not $old.complete -and $old.owned_job.all_processes_closed -and $old.owned_job.returncode -eq 1)){throw 'original_refusal_not_closed'}
if(-not($size.finished -and $size.complete -and $size.owned_job.all_processes_closed -and $size.owned_job.returncode -eq 0) -or $size.owned_job.descendants_terminated){throw 'size_audit_not_closed'}
$paths=[ordered]@{
 'preparation-owner.json'=$oldPath
 'preparation-verification.json'=(Join-Path $data 'Reviews\portable-startup310-bundle-01\verification.json')
 'preparation-source.json'=(Join-Path $ctl 'portable-startup310-source-01\source.json')
 'preparation-entry.py'=(Join-Path $ctl 'prepare-startup17-bundle-310.py')
 'source-tests.log'=(Join-Path $data 'Reviews\portable-startup310-bundle-01\source-tests.log')
 'size-owner.json'=$sizePath
 'size-verification.json'=(Join-Path $ctl 'portable-startup310-size-01\verification.json')
 'size-entry.py'=(Join-Path $ctl 'inspect-startup17-size-310.py')
 'export-startup310-refusal.ps1'=$PSCommandPath
}
foreach($phase in @('preparation','size')){
 $folder=if($phase -eq 'preparation'){Join-Path $data 'Reviews\portable-startup310-bundle-job-01'}else{Join-Path $ctl 'portable-startup310-size-job-01'}
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('limits-after.json','limits-after.json'))){$paths[$phase+'-'+$pair[0]]=Join-Path $folder $pair[1]}
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null;$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 256KB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'closed_file_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_startup310_original_preparation_refusal_and_size_audit';files=$rows;total_bytes=$total;original_refusal_preserved=$true;models_executed=$false;native17_started=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json';[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
