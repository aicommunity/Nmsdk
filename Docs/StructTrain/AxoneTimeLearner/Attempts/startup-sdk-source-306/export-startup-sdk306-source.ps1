$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'startup-sdk306-source-receipt-01'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$ownerPath=Join-Path $ctl 'startup-sdk306-owner-01\result.json'
if((Get-Item -LiteralPath $ownerPath).Length -gt 262144){throw 'owner_size_budget'}
$owner=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json
foreach($job in @($owner.qualification_owned_job,$owner.preparation_owned_job)){
 if(-not($job.all_processes_closed -and $job.returncode -eq 0 -and $job.execution -eq 'completed' -and $job.validity -eq 'valid') -or $job.descendants_terminated){throw 'source_phase_not_naturally_closed'}
}
if(-not($owner.qualification.complete -and $owner.preparation.complete)){throw 'source_phases_not_complete'}
$paths=[ordered]@{
 'source.json'=(Join-Path $ctl 'startup-sdk306-source-01\source.json')
 'entry.py'=(Join-Path $ctl 'prepare-build-interleaved-sdk-306.py')
 'initialization.json'=(Join-Path $data 'Setup\prepare-axone-startup-d23db61e-01\initialization.json')
 'build-request.json'=(Join-Path $data 'Reviews\startup-sdk306-build-01\request.json')
 'build-process.json'=(Join-Path $data 'Reviews\startup-sdk306-build-01\owned-process.json')
 'build-limits-before.json'=(Join-Path $data 'Reviews\startup-sdk306-build-01\limits-before-exec.json')
 'export-startup-sdk306-source.ps1'=$PSCommandPath
}
foreach($phase in @('qualify','prepare')){
 $paths[$phase+'-verification.json']=Join-Path $data ('Reviews\startup-sdk306-'+$phase+'-01\verification.json')
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$phase+'-'+$pair[0]]=Join-Path $data ('Reviews\startup-sdk306-'+$phase+'-01\'+$pair[1])
 }
}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 262144){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 524288){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_startup_sdk306_closed_source_and_preparation_receipt';files=$rows;total_bytes=$total;compiled_root='d23db61ea8a51d341b88c1be1fb756560437b141';source_and_preparation_complete=$true;full_build_complete_attested=$false;tests_executed=$false;models_executed=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
