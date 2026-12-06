$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'bank-feedback285-publication-01'
$entries=@()
foreach($attempt in @('01','02','03')){
 $owner=Join-Path $ctl ('bank-feedback285-owner-'+$attempt+'\result.json')
 if((Get-Item -LiteralPath $owner).Length -gt 1MB){throw 'oversize owner'}
 $v=[IO.File]::ReadAllText($owner)|ConvertFrom-Json
 if(-not($v.finished -and $v.owned_job.all_processes_closed)){throw 'owner not closed'}
 if($attempt -eq '03'){
  if($v.complete -or $v.owned_job.returncode -ne 1 -or $v.owned_job.execution -ne 'descendants_remaining' -or -not $v.owned_job.descendants_terminated){throw 'original residual refusal not preserved'}
 }elseif($v.complete -or $v.owned_job.returncode -ne 1 -or $v.owned_job.descendants_terminated){throw 'original refusal not preserved'}
 $entries += ,@(('owner-'+$attempt+'.json'),$owner)
 $entries += ,@(('source-'+$attempt+'.json'),(Join-Path $ctl ('bank-feedback285-source-'+$attempt+'\source.json')))
 $entries += ,@(('verification-'+$attempt+'.json'),(Join-Path $data ('Reviews\bank-feedback285-source-'+$attempt+'\verification.json')))
 $entries += ,@(('job-'+$attempt+'.json'),(Join-Path $data ('Reviews\bank-feedback285-job-'+$attempt+'\result.json')))
}
$refusal=Join-Path $ctl 'bank-feedback285-admission-owner-01\result.json'
if((Get-Item -LiteralPath $refusal).Length -gt 1MB){throw 'oversize refusal'}
$v=[IO.File]::ReadAllText($refusal)|ConvertFrom-Json
if(-not($v.finished -and $v.owned_job.all_processes_closed) -or $v.complete -or $v.owned_job.returncode -ne 1 -or $v.owned_job.descendants_terminated){throw 'finite reader refusal not preserved'}
$entries += ,@('admission-refusal-owner.json',$refusal)
$entries += ,@('admission-refusal-source.json',(Join-Path $ctl 'bank-feedback285-admission-source-01\source.json'))
$entries += ,@('admission-refusal-verification.json',(Join-Path $data 'Reviews\bank-feedback285-admission-01\verification.json'))
$entries += ,@('admission-refusal-job.json',(Join-Path $data 'Reviews\bank-feedback285-admission-job-01\result.json'))
$admission=Join-Path $ctl 'bank-feedback285-admission-owner-02\result.json'
if((Get-Item -LiteralPath $admission).Length -gt 1MB){throw 'oversize admission'}
$v=[IO.File]::ReadAllText($admission)|ConvertFrom-Json
if(-not($v.finished -and $v.complete -and $v.owned_job.all_processes_closed) -or $v.owned_job.returncode -ne 0 -or $v.owned_job.descendants_terminated){throw 'finite admission not accepted'}
$entries += ,@('admission-owner.json',$admission)
$entries += ,@('admission-source.json',(Join-Path $ctl 'bank-feedback285-admission-source-02\source.json'))
$entries += ,@('admission-verification.json',(Join-Path $data 'Reviews\bank-feedback285-admission-02\verification.json'))
$entries += ,@('admission-job.json',(Join-Path $data 'Reviews\bank-feedback285-admission-job-02\result.json'))
foreach($unit in @('Test_PulseLib_AxoneManagedTraining','Test_PulseLib_AxoneNativeProbe')){
 foreach($name in @('syntax.json','stdout.log','stderr.log')){
  $entries += ,@(($unit+'-'+$name),(Join-Path $data ('Reviews\bank-feedback285-source-03\'+$unit+'\'+$name)))
 }
}
if(Test-Path -LiteralPath $out){throw 'publication exists'}
$null=New-Item -ItemType Directory -Path $out
$rows=@()
foreach($entry in $entries){
 $item=Get-Item -LiteralPath $entry[1]
 if($item.Length -gt 1MB){throw 'oversize receipt'}
 $hash=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
 $target=Join-Path $out $entry[0]
 $stream=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$raw=[IO.File]::ReadAllBytes($item.FullName);$stream.Write($raw,0,$raw.Length)}finally{$stream.Dispose()}
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'copy mismatch'}
 $rows += [ordered]@{name=$entry[0];source=$item.FullName;bytes=$item.Length;sha256=$hash}
}
$manifest=[ordered]@{kind='axone_bank_feedback_source_transport_manifest';observed_utc=[DateTime]::UtcNow.ToString('o');files=$rows;models_executed=$false;physical_hypothesis_verified=$false}
$path=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($path,($manifest|ConvertTo-Json -Depth 5)+[char]10,[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;bytes=($rows|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
