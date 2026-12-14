$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output=Join-Path $ctl 'frozen-control297-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $output|Out-Null
$paths=[ordered]@{}
foreach($n in @('01','02')){
 $paths[$n+'-owner.json']=Join-Path $ctl ('frozen-control297-owner-'+$n+'\result.json')
 $paths[$n+'-verification.json']=Join-Path $data ('Reviews\frozen-control297-source-'+$n+'\verification.json')
 $paths[$n+'-source.json']=Join-Path $ctl ('frozen-control297-source-'+$n+'\source.json')
 $paths[$n+'-plan.json']=Join-Path $data ('Reviews\frozen-control297-source-'+$n+'\plan.json')
 $job=Join-Path $data ('Reviews\frozen-control297-job-'+$n)
 $cli=Join-Path $data ('Reviews\frozen-control297-source-'+$n+'\unqualified-cli-job')
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$n+'-'+$pair[0]]=Join-Path $job $pair[1]
  $paths[$n+'-cli-'+$pair[0]]=Join-Path $cli $pair[1]
 }
}
$paths['01-source-tests.log']=Join-Path $data 'Reviews\frozen-control297-source-01\source-tests.log'
$paths['publication-owner.json']=Join-Path $ctl 'frozen-control297-publication-owner-01\result.json'
$paths['publication-verification.json']=Join-Path $data 'Reviews\frozen-control297-publication-01\verification.json'
$paths['publication-source.json']=Join-Path $ctl 'frozen-control297-publication-source-01\source.json'
$paths['publication.json']=Join-Path $ctl 'frozen-control297-source-02\publication.json'
$paths['publication-candidate.json']=Join-Path $ctl 'frozen-control297-publication-source-01\publication-candidate.json'
$job=Join-Path $data 'Reviews\frozen-control297-publication-job-01'
foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){$paths['publication-'+$pair[0]]=Join-Path $job $pair[1]}
$paths['export-frozen-control-297.ps1']=$PSCommandPath
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 262144){throw 'total_budget'}
 $target=Join-Path $output $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_frozen_control297_technical_receipt';files=$rows;total_bytes=$total;models_executed=$false;tests_repeated=$false;original_negative_owner_promoted=$false;physical_1plus10_qualified=$false}
$path=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($path,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
