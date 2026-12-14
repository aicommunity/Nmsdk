$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'startup-targeted307-completed-receipt-02'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
foreach($name in @('startup-sdk306-owner-01','startup-targeted307-source-owner-01','startup-targeted307-artifacts-owner-01')){
 $path=Join-Path $ctl ($name+'\result.json')
 if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'owner_size_budget'}
 $owner=[IO.File]::ReadAllText($path)|ConvertFrom-Json
 if(-not($owner.finished -and $owner.complete)){throw 'owner_not_complete'}
 if($name -eq 'startup-sdk306-owner-01'){$job=$owner.build_owned_job}else{$job=$owner.owned_job}
 if(-not($job.all_processes_closed -and $job.execution -eq 'completed' -and $job.validity -eq 'valid' -and $job.returncode -eq 0) -or $job.descendants_terminated){throw 'job_not_naturally_closed'}
}
$paths=[ordered]@{
 'build-owner.json'=(Join-Path $ctl 'startup-sdk306-owner-01\result.json')
 'build-controller.json'=(Join-Path $ctl 'startup-sdk306-owner-01\build-controller\result.json')
 'build-observer.json'=(Join-Path $ctl 'startup-sdk306-owner-01\auxiliary-observer.json')
 'build-inventory.log'=(Join-Path $ctl 'startup-sdk306-owner-01\build-controller\native-inventory.stdout.log')
 'build-profile.json'=(Join-Path $data 'Builds\build-axone-startup-d23db61e-01\build-result.json')
 'export-completed-startup-307.ps1'=$PSCommandPath
}
foreach($phase in @('source','artifacts')){
 $sourceName=if($phase -eq 'source'){'startup-targeted307-source-01'}else{'startup-targeted307-artifacts-source-01'}
 $paths[$phase+'-source.json']=Join-Path $ctl ($sourceName+'\source.json')
 $paths[$phase+'-owner.json']=Join-Path $ctl ('startup-targeted307-'+$phase+'-owner-01\result.json')
 $paths[$phase+'-verification.json']=Join-Path $data ('Reviews\startup-targeted307-'+$phase+'-01\verification.json')
 $paths[$phase+'-contract.json']=Join-Path $data ('Reviews\startup-targeted307-'+$phase+'-01\diagnostic-contract.json')
}
$paths['source-tests.log']=Join-Path $data 'Reviews\startup-targeted307-source-01\source-tests.log'
foreach($phase in @('build','source','artifacts')){
 if($phase -eq 'build'){$folder=Join-Path $data 'Reviews\startup-sdk306-build-01'}else{$folder=Join-Path $data ('Reviews\startup-targeted307-'+$phase+'-job-01')}
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('limits-after.json','limits-after.json'))){
  $paths[$phase+'-'+$pair[0]]=Join-Path $folder $pair[1]
 }
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'preflight_per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 4MB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_startup_completed_build_source_and_artifact_receipt';files=$rows;total_bytes=$total;compiled_root='d23db61ea8a51d341b88c1be1fb756560437b141';source_tests_run=12;full_build_complete=$true;runtime_artifacts_admitted=$true;native17_executed=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
