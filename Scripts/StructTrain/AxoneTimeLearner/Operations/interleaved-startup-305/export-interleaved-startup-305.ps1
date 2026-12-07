$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'interleaved-startup305-receipt-01'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$paths=[ordered]@{'export-interleaved-startup-305.ps1'=$PSCommandPath}
foreach($attempt in @('01','02','03')){
 $owner=Join-Path $ctl ('interleaved-startup305-owner-'+$attempt+'\result.json')
 if((Get-Item -LiteralPath $owner).Length -gt 65536){throw 'oversize_owner'}
 $v=[IO.File]::ReadAllText($owner)|ConvertFrom-Json
 if(-not($v.finished -and $v.owned_job.all_processes_closed)){throw 'owner_not_closed'}
 if($attempt -ne '03'){
  if($v.complete -or $v.owned_job.returncode -ne 1 -or $v.owned_job.descendants_terminated){throw 'original_failure_not_preserved'}
 }elseif($v.complete -or $v.owned_job.returncode -ne 0 -or -not $v.owned_job.descendants_terminated -or $v.owned_job.execution -ne 'descendants_remaining'){throw 'original_auxiliary_refusal_not_preserved'}
 $paths['owner-'+$attempt+'.json']=$owner
 $paths['source-'+$attempt+'.json']=Join-Path $ctl ('interleaved-startup305-source-'+$attempt+'\source.json')
 $paths['verification-'+$attempt+'.json']=Join-Path $data ('Reviews\interleaved-startup305-source-'+$attempt+'\verification.json')
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$attempt+'-'+$pair[0]]=Join-Path $data ('Reviews\interleaved-startup305-job-'+$attempt+'\'+$pair[1])
 }
}
foreach($role in @('observer','admission')){
 $owner=Join-Path $ctl ('interleaved-startup305-'+$role+'-owner-01\result.json')
 if((Get-Item -LiteralPath $owner).Length -gt 65536){throw 'oversize_owner'}
 $v=[IO.File]::ReadAllText($owner)|ConvertFrom-Json
 if(-not($v.finished -and $v.complete -and $v.owned_job.all_processes_closed -and $v.owned_job.returncode -eq 0) -or $v.owned_job.descendants_terminated){throw 'closed_metadata_admission_required'}
 $paths[$role+'-owner.json']=$owner
 $paths[$role+'-entry.py']=Join-Path $ctl ($role.Substring(0,$role.Length - 1)+'e-interleaved-startup-305.py')
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$role+'-'+$pair[0]]=Join-Path $data ('Reviews\interleaved-startup305-'+$role+'-job-01\'+$pair[1])
 }
}
$paths['observer-entry.py']=Join-Path $ctl 'observe-interleaved-startup-305.py'
$paths['admission-entry.py']=Join-Path $ctl 'admit-interleaved-startup-305.py'
$paths['observer-verification.json']=Join-Path $ctl 'interleaved-startup305-observer-01\verification.json'
$paths['admission-verification.json']=Join-Path $data 'Reviews\interleaved-startup305-admission-01\verification.json'
$paths['admission-source.json']=Join-Path $ctl 'interleaved-startup305-admission-source-01\source.json'
foreach($unit in @('AxoneArborInterleavedTraining','Test_PulseLib_AxoneNativeProbe')){
 foreach($name in @('syntax.json','stdout.log','stderr.log')){
  $paths[$unit+'-'+$name]=Join-Path $data ('Reviews\interleaved-startup305-source-03\'+$unit+'\'+$name)
 }
}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 262144){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_interleaved_startup305_source_syntax_technical_receipt';files=$rows;total_bytes=$total;native_tests_executed=$false;training_repeated=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
