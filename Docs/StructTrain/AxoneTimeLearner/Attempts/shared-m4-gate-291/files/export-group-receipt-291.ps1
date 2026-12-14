$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$review='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\shared-m4-gate291-source-01'
$job='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\shared-m4-gate291-job-01'
$output=Join-Path $ctl 'shared-m4-gate291-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt_required'}
$null=New-Item -ItemType Directory -Path $output
$script:rows=@();$script:total=0
function Copy-Receipt([string]$Name,[string]$Path){
 if((Get-Item -LiteralPath $Path).Length -gt 1MB){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($Path);$script:total+=$raw.Length
 if($script:total -gt 512KB){throw 'total_budget'}
 $target=Join-Path $output $Name;[IO.File]::WriteAllBytes($target,$raw)
 $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'source_changed'}
 $script:rows+=[pscustomobject]@{name=$Name;source=$Path;bytes=$raw.Length;sha256=$hash}
}
$paths=[ordered]@{
 'owner.json'=(Join-Path $ctl 'shared-m4-gate291-owner-01\result.json')
 'verification.json'=(Join-Path $review 'verification.json')
 'prepared-contract.json'=(Join-Path $review 'diagnostic-contract.json')
 'source-tests.log'=(Join-Path $review 'source-tests.log')
 'source.json'=(Join-Path $ctl 'shared-m4-gate291-source-01\source.json')
 'job.json'=(Join-Path $job 'result.json')
 'request.json'=(Join-Path $job 'request.json')
 'process.json'=(Join-Path $job 'owned-process.json')
 'export-group-receipt-291.ps1'=$PSCommandPath
}
foreach($name in $paths.Keys){Copy-Receipt $name $paths[$name]}
$index=0;$slots=0
foreach($fixture in Get-ChildItem -LiteralPath (Join-Path $review 'job-fixtures') -Directory | Sort-Object Name){
 $registry=Join-Path $fixture.FullName 'registry'
 if(-not (Test-Path -LiteralPath $registry)){continue}
 if($index -ge 3){throw 'fixture_count_budget'}
 foreach($pair in @(@('capability','capability.json'),@('ledger','ledger.json'))){Copy-Receipt ('fixture'+$index+'-'+$pair[0]+'.json') (Join-Path $registry $pair[1])}
 $groups=@(Get-ChildItem -LiteralPath (Join-Path $registry 'groups') -Directory)
 if($groups.Count -ne 1){throw 'one_fixture_group_required'}
 $directory=$groups[0].FullName
 $path=Join-Path $directory 'manifest.json'
 Copy-Receipt ('fixture'+$index+'-manifest.json') $path
 if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'metadata_budget'}
 $manifest=ConvertFrom-Json ([IO.File]::ReadAllText($path))
 if(@($manifest.workers).Count -notin @(1,10)){throw 'fixture_worker_count'}
 for($ordinal=0;$ordinal -lt @($manifest.workers).Count;$ordinal++){
  $worker=Join-Path $directory ('w'+$ordinal)
  foreach($pair in @(@('result','result.json'),@('identity','owned-process.json'),@('admission','admission.json'))){
   Copy-Receipt ('fixture'+$index+'-w'+$ordinal+'-'+$pair[0]+'.json') (Join-Path $worker $pair[1])
  }
  $slots++
 }
 $index++
}
if($index -ne 3 -or $slots -ne 12){throw 'exact_kernel_fixture_inventory'}
$manifest=[ordered]@{kind='axone_shared_m4_group291_technical_receipt';created_utc=[DateTime]::UtcNow.ToString('o');files=$rows;models_executed=$false;physical_1plus10_qualified=$false;actual_private_fixture_jobs=$slots;actual_private_fixture_groups=$index;total_bytes=$total}
$target=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($target,(($manifest|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{output=$output;files=$rows.Count;total_bytes=$total;fixture_jobs=$slots;manifest_bytes=(Get-Item -LiteralPath $target).Length;manifest_sha256=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
