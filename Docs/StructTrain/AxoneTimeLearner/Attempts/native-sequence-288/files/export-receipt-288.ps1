$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$reviews='E:\Nmsdk-AxoneTimeLearner-Data\Reviews'
$output=Join-Path $ctl 'native-sequence288-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt_required'}
$paths=[ordered]@{
 'source.json'=(Join-Path $ctl 'native-sequence288-source-01\source.json')
 'launch.json'=(Join-Path $ctl 'native-sequence288-source-01\launch.json')
 'qualification.json'=(Join-Path $ctl 'native-sequence288-qualification-01\result.json')
 'qualification-owner.json'=(Join-Path $ctl 'native-sequence288-qualification-owner-01\result.json')
 'source-tests.log'=(Join-Path $ctl 'native-sequence288-qualification-01\source-tests.log')
 'qualification-job.json'=(Join-Path $reviews 'native-sequence288-qualification-01\result.json')
 'qualification-request.json'=(Join-Path $reviews 'native-sequence288-qualification-01\request.json')
 'qualification-process.json'=(Join-Path $reviews 'native-sequence288-qualification-01\owned-process.json')
 'handoff.json'=(Join-Path $ctl 'native-sequence288-handoff-01\result.json')
 'handoff-owner.json'=(Join-Path $ctl 'native-sequence288-handoff-owner-01\result.json')
 'handoff-job.json'=(Join-Path $reviews 'native-sequence288-handoff-01\result.json')
 'handoff-request.json'=(Join-Path $reviews 'native-sequence288-handoff-01\request.json')
 'handoff-process.json'=(Join-Path $reviews 'native-sequence288-handoff-01\owned-process.json')
 'ready.json'=(Join-Path $ctl 'native-sequence288-owner-01\ready.json')
 'old-waiter-preserved.json'=(Join-Path $ctl 'shared216278-native-owner-01\result.json')
 'replacement-snapshot.json'=(Join-Path $ctl 'native-sequence288-owner-01\result.json')
 'g08-finalizer.json'=(Join-Path $ctl 'peer-main-queue272-g08-finalizer-01\result.json')
 'export-receipt-288.ps1'=$PSCommandPath
}
$null=New-Item -ItemType Directory -Path $output
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$info=Get-Item -LiteralPath $path
 if($info.Length -gt 1MB){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length
 if($total -gt 512KB){throw 'receipt_total_budget'}
 $target=Join-Path $output $name
 [IO.File]::WriteAllBytes($target,$raw)
 $digest=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $digest){throw 'source_changed_during_copy'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$digest}
}
$proof=ConvertFrom-Json ([IO.File]::ReadAllText((Join-Path $output 'handoff.json')))
$owner=ConvertFrom-Json ([IO.File]::ReadAllText((Join-Path $output 'handoff-owner.json')))
if(-not $proof.complete -or -not $owner.complete -or -not $owner.owned_job.all_processes_closed -or $owner.owned_job.returncode -ne 0){throw 'handoff_not_accepted'}
$manifest=[ordered]@{kind='axone_native_sequence288_technical_receipt';created_utc=[DateTime]::UtcNow.ToString('o');files=$rows;models_repeated=$false;scientific_series_completed_by_handoff=$false;total_bytes=$total}
[IO.File]::WriteAllText((Join-Path $output 'manifest.json'),(($manifest|ConvertTo-Json -Depth 5)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{output=$output;files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath (Join-Path $output 'manifest.json')).Length;manifest_sha256=(Get-FileHash -LiteralPath (Join-Path $output 'manifest.json') -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
