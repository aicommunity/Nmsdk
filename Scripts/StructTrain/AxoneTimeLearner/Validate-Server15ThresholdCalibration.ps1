[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$controller="$control\Validate-Server15NativeStudy-v3.ps1";$seal="$control\Seal-Server15Attempt-profile-v8.py"
$analysisSeal="$control\Seal-Server15Attempt-learned-readout-v23.py"
foreach($entry in @(
    @{path=$controller;sha='BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'},
    @{path=$seal;sha='C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'},
    @{path=$analysisSeal;sha='E2EDA426BFB85647DF73235F5127428C0F8AC52DAF6F4D31B1502C52B1A2FAE4'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Threshold execution dependency changed'}
}
$native='learned-readout-full-c0b02ce9-01';$deadline=[DateTime]::UtcNow.AddHours(12)
$analyses=@("$native-analysis-01","$native-archive-regressions-01","$native-readout-regressions-01","$native-probe-regressions-01")
while($true){
    $pending=$false
    foreach($id in $analyses){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(!(Test-Path -LiteralPath $closed)){$pending=$true;continue}
        if((Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){
            throw "Required learned replay analysis failed: $id. Threshold SDK was not created."
        }
    }
    foreach($id in @($native,$native.Replace('-full-','-smoke-'),'build-c0b02ce9-01','prepare-c0b02ce9-01',
        'local-training-full-b63e4554-01','local-training-smoke-b63e4554-01','build-b63e4554-01','prepare-b63e4554-01',
        'network-archive-full-46061b52-01','network-archive-smoke-46061b52-01','build-46061b52-01','prepare-46061b52-01',
        'uniform-node-profile-full-ec479435-01','managed-m4-pilot-full-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior terminal attempt failed: $id. Threshold SDK was not created."
            }
        }
    }
    foreach($id in @('managed-m4-pilot-full-ec479435-01-analysis-01','uniform-node-profile-full-ec479435-01-analysis-01',
        'network-archive-full-46061b52-01-analysis-01','network-archive-full-46061b52-01-readout-analysis-01',
        'network-archive-full-46061b52-01-probe-regressions-01','local-training-full-b63e4554-01-analysis-02')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if((Test-Path -LiteralPath $closed) -and (Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){
            throw "Prior independent analysis failed: $id. Threshold SDK was not created."
        }
    }
    if(!$pending){break}
    if([DateTime]::UtcNow -gt $deadline){throw 'Learned replay acceptance did not close; threshold SDK was not created'}
    Start-Sleep -Seconds 5
}
foreach($id in $analyses){
    & $python -I -S -B $analysisSeal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Learned replay acceptance readback failed'}
}
try{
    & $controller -RootCommit $RootCommit -StudyId 'threshold-calibration' -ProtocolFile 'P6-threshold-calibration-v1.json' `
        -SmokeCase 'AxoneCalibrationCheck.SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation' `
        -PreflightTargets @(
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneRecognitionCapture.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneThresholdCalibration.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj') `
        -WallSeconds 7200 -PrerequisiteAnalysisId "$native-analysis-01" -PrerequisiteNativeGateId $native `
        -RootBranch 'work/axone_timelearner/07-threshold-calibration' -ModuleWorkBranch 'work/axone_timelearner/07-threshold-calibration' `
        -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
}catch{
    $failure=$_;$short=$RootCommit.Substring(0,8)
    foreach($attempt in @(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})){
        $folder="$data\$($attempt.folder)\$($attempt.id)";if(!(Test-Path -LiteralPath $folder)){continue}
        $closed="$data\Seals\$($attempt.id)\pointer.archive.json"
        if(!(Test-Path -LiteralPath $closed)){
            & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $folder --role $attempt.role --seal-id $attempt.id
            if($LASTEXITCODE){throw 'Threshold setup/build sealing failed'}
        }
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $closed
        if($LASTEXITCODE){throw 'Threshold setup/build readback failed'}
    }
    throw $failure
}
