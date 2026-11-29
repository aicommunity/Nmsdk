[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$AnalyzerSha256,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$TrainingAuditSha256,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$AnalyzerSha256=$AnalyzerSha256.ToLowerInvariant();$TrainingAuditSha256=$TrainingAuditSha256.ToLowerInvariant();$SealSha256=$SealSha256.ToLowerInvariant()
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$sdk='C:\Projects\nmsdk-axone-sdks\379222ec';$id='canonical-pilot-full-379222ec-01'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$analyzer="$control\Analyze-Server15CanonicalStudy-v3.py";$trainingAudit="$control\Analyze-Server15CanonicalTraining-v2.py"
$seal="$control\Seal-Server15Attempt-canonical-v1.py";$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
foreach($dependency in @(@{path=$analyzer;sha=$AnalyzerSha256},@{path=$trainingAudit;sha=$TrainingAuditSha256},@{path=$seal;sha=$SealSha256})){
    if((Get-FileHash -LiteralPath $dependency.path).Hash -ne $dependency.sha){throw 'Declared analysis continuation dependency changed'}
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$git=Get-Command git -ErrorAction Stop;& $git.Source --version;if($LASTEXITCODE){throw 'Git closure reader unavailable'}
foreach($previous in @($id,"$id-analysis-01","$id-analysis-02")){
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$previous\pointer.archive.json"
    if($LASTEXITCODE){throw 'Original canonical attempt readback failed'}
}
$previousOutput="$data\Experiments\$id-analysis-02";$failed=Get-Content "$previousOutput\result.json" -Raw | ConvertFrom-Json
if($failed.analysis_complete -ne $false -or $failed.producer_sha256 -ne '6a0c5fb174e504c22d9d8f0976197e7c5dd0c2c99e0bee95d955192dcb92a93e' -or
   $failed.error -ne 'canonical_nonspiking_characterization_incomplete'){
    throw 'The frozen second analysis must have closed with its preserved boundary-label failure before this continuation'
}
$analysisId="$id-analysis-03";$output="$data\Experiments\$analysisId"
if(Test-Path -LiteralPath $output){throw 'Fresh analysis continuation required'}
& $python -I -S -B $analyzer --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
    --gate-pointer "$data\Seals\$id\pointer.archive.json" --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
    --gate-helper $helper --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() `
    --training-audit $trainingAudit --training-audit-sha256 $TrainingAuditSha256 --correct-characterization-boundary-threshold --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Corrected independent audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
Copy-Item -LiteralPath $analyzer -Destination "$output\analysis-producer.py"
@{kind='axone_analysis_only_continuation';schema_version=1;native_attempt=$id;model_executed=$false;
  original_failed_analysis="$id-analysis-02";original_failed_result_sha256=(Get-FileHash "$previousOutput\result.json").Hash.ToLowerInvariant();
  original_failed_pointer_sha256=(Get-FileHash "$data\Seals\$id-analysis-02\pointer.archive.json").Hash.ToLowerInvariant();
  analyzer_sha256=$AnalyzerSha256;training_audit_sha256=$TrainingAuditSha256;
  correction='numeric relative tolerance name; one original cal16 threshold label verified against actual physical snapshot and pre-edit controller journal';
  original_sdk_and_native_data_modified=$false;ended_utc=[DateTime]::UtcNow.ToString('o')} |
  ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$output\continuation.json" -Encoding UTF8
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id $analysisId
if($LASTEXITCODE){throw 'Corrected canonical audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
if($LASTEXITCODE){throw 'Corrected canonical audit readback failed'}
if($analysisExit){throw 'Corrected canonical audit failed; preserve this attempt and inspect the reason without rerunning the model'}
