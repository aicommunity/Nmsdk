$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'server14_only'}
$ctl='C:\Projects\nmsdk-axone-control';$out=Join-Path $ctl 'retained-g09-copy303-receipt-01'
$dest='\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data\Reviews\retained-g09-copy303-receipt-01'
if((Test-Path -LiteralPath $out) -or (Test-Path -LiteralPath $dest)){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $out|Out-Null
$ownerPath=Join-Path $ctl 'retained-g09-copy303-owner-01\result.json'
if((Get-Item -LiteralPath $ownerPath).Length -gt 65536){throw 'oversize_owner'}
$owner=ConvertFrom-Json ([IO.File]::ReadAllText($ownerPath))
if(-not $owner.finished -or -not $owner.complete -or -not $owner.owned_job.all_processes_closed -or $owner.owned_job.descendants_terminated -or $owner.owned_job.returncode -ne 0){throw 'closed_copy_owner'}
$paths=[ordered]@{
 'owner.json'=$ownerPath
 'verification.json'=(Join-Path $ctl 'retained-g09-copy303-01\verification.json')
 'source.json'=(Join-Path $ctl 'retained-g09-copy303-source-01\source.json')
 'git-import.json'=(Join-Path $ctl 'retained-g09-copy303-01\git-import.json')
 'export-retained-g09-copy303.ps1'=$PSCommandPath
}
foreach($name in @('result.json','request.json','owned-process.json','limits-before-exec.json','stdout.log','stderr.log')){
 $paths['job-'+$name]=Join-Path $ctl ('retained-g09-copy303-job-01\'+$name)
}
$copies=@(Get-ChildItem -LiteralPath (Join-Path $ctl 'retained-g09-copy303-01') -Filter 'copied-*.json' -File)
if($copies.Count -ne 10){throw 'ten_copy_receipts'}
foreach($file in $copies){$paths[$file.Name]=$file.FullName}
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 131072){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_retained_g09_primary_copy303_technical_receipt';files=$rows;total_bytes=$total;Native_repeated=$false;mapping_changed=$false;group_completion_promoted=$false;full_numeric_reading_attested=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
New-Item -ItemType Directory -Path $dest|Out-Null
foreach($name in @('manifest.json')+@($rows|ForEach-Object {$_.name})){
 $source=Join-Path $out $name;$target=Join-Path $dest $name
 Copy-Item -LiteralPath $source -Destination $target
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash){throw 'server15_transport_mismatch'}
}
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant();server15_receipt=$dest}|ConvertTo-Json -Compress
