$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'p8-common-input304-receipt-01';if(Test-Path -LiteralPath $out){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $out|Out-Null
$paths=[ordered]@{
 'owner.json'=(Join-Path $ctl 'p8-common-input304-source-owner-01\result.json')
 'verification.json'=(Join-Path $data 'Reviews\p8-common-input304-source-01\verification.json')
 'source.json'=(Join-Path $ctl 'p8-common-input304-source-01\source.json')
 'source-tests.log'=(Join-Path $data 'Reviews\p8-common-input304-source-01\source-tests.log')
 'publication-owner.json'=(Join-Path $ctl 'p8-common-input304-publication-owner-01\result.json')
 'publication-verification.json'=(Join-Path $data 'Reviews\p8-common-input304-publication-01\verification.json')
 'publication-source.json'=(Join-Path $ctl 'p8-common-input304-publication-source-01\source.json')
 'publication.json'=(Join-Path $ctl 'p8-common-input304-source-01\publication.json')
 'export-p8-common-inputs-304.ps1'=$PSCommandPath
}
foreach($group in @(@('source','Reviews\p8-common-input304-source-job-01'),@('publication','Reviews\p8-common-input304-publication-job-01'))){
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$group[0]+'-'+$pair[0]]=Join-Path $data ($group[1]+'\'+$pair[1])
 }
}
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 131072){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$v=[ordered]@{kind='axone_p8_common_input304_technical_receipt';files=$rows;total_bytes=$total;experiments_performed=$false;tests_repeated=$false;runtime_enabled=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($v|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
