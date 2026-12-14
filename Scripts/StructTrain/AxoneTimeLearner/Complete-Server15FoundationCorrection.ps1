[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Auditor,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$AuditorSha256,
    [Parameter(Mandatory=$true)][string]$CorrectionProtocol,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$CorrectionProtocolSha256,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$sdk='C:\Projects\nmsdk-axone-sdks\6d672d96'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$seal="$control\Seal-Server15Attempt-foundation-v2.py";$sealSha='8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$id='foundation-full-6d672d96-01'
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)){throw 'New control namespace required'}
New-Item -ItemType Directory -Path $output | Out-Null
$state=[ordered]@{kind='foundation_corrected_postprocessing';schema_version=1;complete=$false;finished=$false;
    status='validating';process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');models_executed=$false;
    build_repeated=$false;native_143_replayed=$false;analyses=@();producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
function Save-State {
    [IO.File]::WriteAllText("$output\state.json",($script:state|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
}
function Close-Analysis([string]$folder,[string]$name,[int]$code) {
    if(!(Test-Path -LiteralPath "$folder\result.json")){throw "Analysis has no terminal record: $name"}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$folder\controller-producer.ps1"
    Copy-Item -LiteralPath $CorrectionProtocol -Destination "$folder\recognition-correction-protocol.json"
    if($name -match '-source-analysis-') {Copy-Item -LiteralPath $Auditor -Destination "$folder\corrected-source-auditor.py"}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $folder --role analysis --seal-id $name
    if($LASTEXITCODE){throw "Analysis sealing failed: $name"}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$name\pointer.archive.json"
    if($LASTEXITCODE){throw "Analysis readback failed: $name"}
    $p=Get-Content -LiteralPath "$data\Seals\$name\pointer.archive.json" -Raw|ConvertFrom-Json
    $script:state.analyses+=@{id=$name;exit_code=$code;analysis_complete=$p.status.analysis_complete};Save-State
    if($code -ne 0 -or $p.status.analysis_complete -ne $true){throw "Independent analysis failed: $name"}
}
try {
    if((Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $sealSha -or
       (Get-FileHash -LiteralPath $Auditor).Hash.ToLowerInvariant() -ne $AuditorSha256 -or
       (Get-FileHash -LiteralPath $CorrectionProtocol).Hash.ToLowerInvariant() -ne $CorrectionProtocolSha256){throw 'Declared producer or correction changed'}
    $sourceOutput="$data\Experiments\$id-source-analysis-03";$joinOutput="$data\Experiments\$id-integration-analysis-01"
    foreach($p in @($sourceOutput,$joinOutput,"$data\Seals\$id-source-analysis-03","$data\Seals\$id-integration-analysis-01")){
        if(Test-Path -LiteralPath $p){throw 'Existing analysis namespace requires separate inspection'}
    }
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1";Save-State
    $helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py";$helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant()
    $state.status='auditing_source_with_explicit_reference_correction';Save-State
    & $python -I -S -B $Auditor --combined-foundation --data-root $data --archive-id $archive `
        --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --pilot-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
        --dendritic-pointer "$data\Seals\passive-transfer-full-9db86b41-01\pointer.archive.json" `
        --recognition-reference-pointer "$data\Seals\historical-recognition-reference-full-9db86b41-01\pointer.archive.json" `
        --correction-protocol $CorrectionProtocol --archive-adapter $seal --archive-adapter-sha256 $sealSha `
        --gate-helper $helper --gate-helper-sha256 $helperSha --output $sourceOutput
    Close-Analysis $sourceOutput "$id-source-analysis-03" $LASTEXITCODE
    $state.status='joining_source_and_passive_audits';Save-State
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15FoundationIntegration.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --source-analysis-pointer "$data\Seals\$id-source-analysis-03\pointer.archive.json" `
        --passive-analysis-pointer "$data\Seals\$id-passive-analysis-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha --output $joinOutput
    Close-Analysis $joinOutput "$id-integration-analysis-01" $LASTEXITCODE
    $state.complete=$true;$state.status='corrected_source_and_join_audits_passed_without_model_replay'
}catch{$state.error=$_.Exception.Message;$state.status='stopped_without_retry'}
finally{$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
