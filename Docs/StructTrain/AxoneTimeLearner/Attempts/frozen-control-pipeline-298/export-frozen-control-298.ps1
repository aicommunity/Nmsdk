$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output=Join-Path $ctl 'frozen-control298-receipt-02'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $output | Out-Null
$paths=[ordered]@{
 'owner.json'=(Join-Path $ctl 'frozen-control298-source-owner-01\result.json')
 'verification.json'=(Join-Path $data 'Reviews\frozen-control298-source-01\verification.json')
 'source.json'=(Join-Path $ctl 'frozen-control298-source-01\source.json')
 'launch.json'=(Join-Path $data 'Reviews\frozen-control298-source-01\launch.json')
 'source-tests.log'=(Join-Path $data 'Reviews\frozen-control298-source-01\source-tests.log')
 'publication-owner.json'=(Join-Path $ctl 'frozen-control298-publication-owner-01\result.json')
 'publication-verification.json'=(Join-Path $data 'Reviews\frozen-control298-publication-01\verification.json')
 'publication-source.json'=(Join-Path $ctl 'frozen-control298-publication-source-01\source.json')
 'publication-candidate.json'=(Join-Path $ctl 'frozen-control298-publication-source-01\publication-candidate.json')
 'publication.json'=(Join-Path $ctl 'frozen-control298-source-01\publication.json')
 'export-frozen-control-298.ps1'=$PSCommandPath
 'first-export-frozen-control-298.ps1'=(Join-Path $ctl 'frozen-control298-receipt-01\export-frozen-control-298.ps1')
}
foreach($group in @(
 @('source','Reviews\frozen-control298-source-job-01'),
 @('cli','Reviews\frozen-control298-source-01\unqualified-cli-job'),
 @('publication','Reviews\frozen-control298-publication-job-01')
)){
 $job=Join-Path $data $group[1]
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$group[0]+'-'+$pair[0]]=Join-Path $job $pair[1]
 }
}
$paths['source-limits-before.json']=Join-Path $data 'Reviews\frozen-control298-source-job-01\limits-before-exec.json'
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 262144){throw 'total_budget'}
 $target=Join-Path $output $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_frozen_control298_technical_receipt';files=$rows;total_bytes=$total;models_executed=$false;tests_repeated=$false;physical_1plus10_qualified=$false}
$path=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($path,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Compress
