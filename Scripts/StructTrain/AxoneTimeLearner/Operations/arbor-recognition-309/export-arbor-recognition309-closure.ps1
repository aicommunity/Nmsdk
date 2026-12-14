$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'arbor-recognition309-closure-receipt-02'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$ownerPath=Join-Path $ctl 'arbor-recognition309-owner-02\result.json'
if((Get-Item -LiteralPath $ownerPath).Length -gt 1MB){throw 'owner_size_budget'}
$owner=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json;$job=$owner.owned_job
if(-not($owner.finished -and $owner.complete -and $job.all_processes_closed -and $job.execution -eq 'completed' -and $job.validity -eq 'valid' -and $job.returncode -eq 0) -or $job.descendants_terminated){throw 'source_not_naturally_closed'}
$paths=[ordered]@{
 'source.json'=(Join-Path $ctl 'arbor-recognition309-source-02\source.json')
 'owner.json'=$ownerPath
 'verification.json'=(Join-Path $data 'Reviews\arbor-recognition309-source-02\verification.json')
 'export-arbor-recognition309-closure.ps1'=$PSCommandPath
}
foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('limits-after.json','limits-after.json'))){
 $paths[$pair[0]]=Join-Path $data ('Reviews\arbor-recognition309-job-02\'+$pair[1])
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 1MB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'closed_file_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_arbor_recognition309_natural_source_closure';files=$rows;total_bytes=$total;source_attempt='02';source_owner_accepted=$true;Msvc_Zs_units=2;declared_native_fixture_count=34;runtime_linked=$false;native_tests_executed=$false;models_executed=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
