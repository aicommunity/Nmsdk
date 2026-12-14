$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output=Join-Path $ctl 'shared-m4-controls292-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt_required'}
$null=New-Item -ItemType Directory -Path $output
$rows=@();$total=0
$paths=[ordered]@{
 'negative-owner.json'=(Join-Path $ctl 'shared-m4-controls292-source-owner-01\result.json')
 'negative-verification.json'=(Join-Path $data 'Reviews\shared-m4-controls292-source-01\verification.json')
 'negative-source.json'=(Join-Path $ctl 'shared-m4-controls292-source-01\source.json')
 'negative-tests.log'=(Join-Path $data 'Reviews\shared-m4-controls292-source-01\source-tests.log')
 'audit-owner.json'=(Join-Path $ctl 'shared-m4-controls292-audit-owner-01\result.json')
 'audit-verification.json'=(Join-Path $data 'Reviews\shared-m4-controls292-audit-01\verification.json')
 'audit-source.json'=(Join-Path $ctl 'shared-m4-controls292-audit-source-01\source.json')
 'export-control-prerequisites-292.ps1'=$PSCommandPath
}
foreach($stage in @('source','audit')){
 $job=Join-Path $data ('Reviews\shared-m4-controls292-'+$stage+'-job-01')
 foreach($pair in @(@('job','result.json'),@('request','request.json'),@('process','owned-process.json'),@('stdout','stdout.log'),@('stderr','stderr.log'))){
  $paths[$stage+'-'+$pair[0]+'.'+$(if($pair[0] -in @('stdout','stderr')){'log'}else{'json'})]=Join-Path $job $pair[1]
 }
}
foreach($name in $paths.Keys){
 $path=$paths[$name];$f=Get-Item -LiteralPath $path
 if($f.Length -gt 1MB){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length
 if($total -gt 256KB){throw 'total_budget'}
 $target=Join-Path $output $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$manifest=[ordered]@{kind='axone_shared_m4_control292_technical_receipt';created_utc=[DateTime]::UtcNow.ToString('o');files=$rows;total_bytes=$total;models_executed=$false;tests_repeated=$false;original_negative_promoted=$false;runtime_execution_ready=$false}
$target=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($target,(($manifest|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{output=$output;files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $target).Length;manifest_sha256=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
