$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$base='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\joint-calibration376-01'
$out=Join-Path $ctl 'joint-calibration376-receipt-01'
$ownerPath=Join-Path $ctl 'joint-calibration376-owner-01\result.json'
$proofPath=Join-Path $base 'verification.json'
foreach($p in @($ownerPath,$proofPath)){if((Get-Item -LiteralPath $p).Length -gt 1MB){throw 'bounded_metadata'}}
$owner=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json
$proof=[IO.File]::ReadAllText($proofPath)|ConvertFrom-Json
if(!$owner.finished -or $owner.complete -ne $false -or !$proof.finished -or $proof.complete -ne $false){throw 'original_negative_qualification_required'}
$job=$owner.owned_job
if($job.execution -ne 'descendants_remaining' -or $job.validity -ne 'valid' -or $job.returncode -ne 1 -or !$job.all_processes_closed -or !$job.descendants_terminated -or @($job.job_pids_after_main_signal).Count -ne 1 -or $job.job_pids_after_main_signal[0] -ne 5996){throw 'original_known_helper_failure_preserved'}
$reviewPath='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\joint-calibration376-closed-review-02\verification.json'
$reviewOwnerPath=Join-Path $ctl 'joint-calibration376-closed-review-owner-02\result.json'
foreach($p in @($reviewPath,$reviewOwnerPath)){if((Get-Item -LiteralPath $p).Length -gt 1MB){throw 'bounded_review_metadata'}}
$review=[IO.File]::ReadAllText($reviewPath)|ConvertFrom-Json
$reviewOwner=[IO.File]::ReadAllText($reviewOwnerPath)|ConvertFrom-Json
$rj=$reviewOwner.owned_job
if(!$review.complete -or !$reviewOwner.complete -or !$review.finished -or !$reviewOwner.finished -or $review.original_whole_qualification_accepted -ne $false -or $review.kind -ne 'axone_joint_calibration_closed_source_artifact_review'){throw 'separate_source_review_required'}
if($rj.execution -ne 'completed' -or $rj.validity -ne 'valid' -or $rj.returncode -ne 0 -or !$rj.all_processes_closed -or $rj.descendants_terminated){throw 'natural_review_job_required'}
if($proof.source_tests.tests_run -ne 14 -or $proof.source_tests.failures -ne 0 -or $proof.source_tests.errors -ne 0 -or $proof.source_tests.skipped -ne 0 -or $proof.generated_conditions -ne 400 -or $review.actual_existing_syntax_units -ne 2){throw 'exact_qualification_scope'}
if($proof.models_executed -or $proof.native_fixture_bodies_executed -or $proof.full_P8_accepted){throw 'source_scope_promoted'}
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$null=New-Item -ItemType Directory -Path $out
$paths=[ordered]@{
 'owner.json'=$ownerPath
 'verification.json'=$proofPath
 'source.json'=(Join-Path $ctl 'joint-calibration376-source-01\source.json')
 'source-records.json'=(Join-Path $base 'source-records.json')
 'source-tests.log'=(Join-Path $base 'source-tests.log')
 'compiler-environment.json'=(Join-Path $base 'compiler-environment.json')
 'compiler-auxiliary-lifecycle.json'=(Join-Path $base 'compiler-auxiliary-lifecycle.json')
 'compiler-auxiliary-timeout.json'=(Join-Path $base 'compiler-auxiliary-timeout.json')
 'closed-review.json'=$reviewPath
 'closed-review-owner.json'=$reviewOwnerPath
 'closed-review-source.json'=(Join-Path $ctl 'joint-calibration376-closed-review-source-02\source.json')
 'refused-review01.json'='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\joint-calibration376-closed-review-01\verification.json'
 'refused-review01-owner.json'=(Join-Path $ctl 'joint-calibration376-closed-review-owner-01\result.json')
 'export-joint-calibration376.ps1'=$PSCommandPath
}
foreach($name in @('result.json','request.json','owned-process.json','limits-before-exec.json','stdout.log','stderr.log')){
 $paths['job-'+$name]=Join-Path $ctl ('joint-calibration376-job-01\'+$name)
 $paths['review-job-'+$name]=Join-Path $ctl ('joint-calibration376-closed-review-job-02\'+$name)
}
foreach($unit in @('AxoneArborThresholdCalibration','Test_PulseLib_AxoneNativeProbe')){
 foreach($name in @('syntax.json','syntax.rsp','stdout.log','stderr.log')){$paths[$unit+'-'+$name]=Join-Path $base ($unit+'\'+$name)}
}
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 524288){throw 'per_file_receipt_bound'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 1048576){throw 'total_receipt_bound'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'closed_source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$manifest=[ordered]@{kind='axone_joint_calibration376_technical_receipt';files=$rows;total_bytes=$total;producer_root=$proof.producer_root;
 original_whole_qualification_accepted=$false;separate_source_artifact_review=$true;
 models_executed=$false;tests_repeated=$false;native_fixture_bodies_executed=$false;full_P8_accepted=$false}
$p=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($p,($manifest|ConvertTo-Json -Depth 4)+[char]10,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $p).Length;manifest_sha256=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
