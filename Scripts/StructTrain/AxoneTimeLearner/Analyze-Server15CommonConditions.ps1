[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$seal="$control\Seal-Server15Attempt-common-conditions-v2.py"
$sealSha='03195856db4428d069d052d7e07a55d7eea12bc47ec0f10189f2420202558713'
if((Get-FileHash $seal).Hash.ToLowerInvariant() -ne $sealSha){throw 'Common conditions archive adapter changed'}
$sdk='C:\Projects\nmsdk-axone-sdks\89d084b1';$id='common-conditions-full-89d084b1-01'
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
# The source and native processes are already closed. This controller never builds or runs a model.
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Closed native input readback failed'}
if((Get-Content "$data\Seals\$id\pointer.archive.json" -Raw | ConvertFrom-Json).status.native_checks_passed -ne $true){throw 'Successful native source required'}
$failureId="$id-input-analysis-preflight-01";$failure="$data\Experiments\$failureId"
if(Test-Path $failure){throw 'Fresh preflight annotation required'}
if(Test-Path "$data\Experiments\$id-input-analysis-01"){throw 'Inspect original analysis output before annotating its preflight failure'}
New-Item -ItemType Directory -Path $failure | Out-Null
@{kind='axone_common_input_corpus_analysis';schema_version=1;analysis_complete=$false;model_executed=$false;
  scientific_verdict=$null;preflight_failure=$true;error='common_input_dependency_changed';
  supplied_archive_adapter_sha256=$sealSha.ToUpperInvariant();actual_archive_adapter_sha256=$sealSha;
  cause='Case-sensitive Python digest comparison received an uppercase PowerShell argument. No native data read or model execution by the failed analysis.';
  original_controller='Validate-Server15CommonConditions-v2.ps1';native_gate=$id;continuation="$id-input-analysis-02"} |
  ConvertTo-Json -Depth 5 | Set-Content -LiteralPath "$failure\result.json" -Encoding UTF8
Copy-Item "$control\Validate-Server15CommonConditions-v2.ps1" "$failure\original-controller.ps1"
Copy-Item $PSCommandPath "$failure\continuation-controller.ps1"
Copy-Item "$control\common-conditions-analysis-continuation-v1.json" "$failure\continuation-recipe.json"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $failure --role analysis --seal-id $failureId
if($LASTEXITCODE){throw 'Preflight failure annotation sealing failed'}
foreach($audit in @(@{script='Analyze-Server15CommonInputCorpus.py';suffix='input-analysis-02'},
                     @{script='Analyze-Server15ReceiverKernel.py';suffix='kernel-analysis-01'})){
    $analysisId="$id-$($audit.suffix)";$output="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\$($audit.script)" `
        --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path "$output\result.json")){throw 'Independent common conditions continuation has no terminal record'}
    Copy-Item $PSCommandPath "$output\controller-producer.ps1"
    Copy-Item "$control\common-conditions-analysis-continuation-v1.json" "$output\continuation-recipe.json"
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'Common conditions audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE){throw 'Common conditions audit readback failed'}
    if($analysisExit){throw 'Independent common conditions audit failed; model data preserved'}
}
