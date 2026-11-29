[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$controller="$control\Validate-Server15NativeStudy-v3.ps1";$seal="$control\Seal-Server15Attempt-profile-v8.py"
$analysisSeal="$control\Seal-Server15Attempt-network-archive-v21.py"
foreach($entry in @(
    @{path=$controller;sha='BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'},
    @{path=$seal;sha='C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'},
    @{path=$analysisSeal;sha='EC7CBA6E99FC71AC70FCCA414B61C1E68F9663B03C5D019ADD1121EFA0FCE3B9'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Local training execution dependency changed'}
}
$native='network-archive-full-46061b52-01'
$analyses=@("$native-analysis-01","$native-readout-analysis-01","$native-probe-regressions-01")
$deadline=[DateTime]::UtcNow.AddHours(12)
while(@($analyses | Where-Object {!(Test-Path -LiteralPath "$data\Seals\$_\pointer.archive.json")}).Count){
    foreach($id in @($native,$native.Replace('-full-','-smoke-'),'build-46061b52-01','prepare-46061b52-01',
        'uniform-node-profile-full-ec479435-01','uniform-node-profile-smoke-ec479435-01',
        'managed-m4-pilot-full-ec479435-01','managed-m4-pilot-smoke-ec479435-01','build-ec479435-01','prepare-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior terminal attempt failed: $id. Local training SDK was not created."
            }
        }
    }
    foreach($id in @($analyses)+@('uniform-node-profile-full-ec479435-01-analysis-01','managed-m4-pilot-full-ec479435-01-analysis-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if((Test-Path -LiteralPath $closed) -and (Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){
            throw "Prior independent analysis failed: $id. Local training SDK was not created."
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Combined acceptance did not close; local training SDK was not created'}
    Start-Sleep -Seconds 5
}
foreach($id in $analyses){
    $closed="$data\Seals\$id\pointer.archive.json"
    & $python -I -S -B $analysisSeal --data-root $data --archive-id $archive --verify-pointer $closed
    if($LASTEXITCODE){throw 'Combined acceptance readback failed'}
    if((Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Combined acceptance was not complete'}
}
try{
    & $controller -RootCommit $RootCommit -StudyId 'local-training' -ProtocolFile 'P5-local-training-v1.json' `
        -SmokeCase 'AxoneLocalPhysicalCheck.PhysicalTeacherUpdatesOnlyThePrivateNonreferenceDelay' `
        -PreflightTargets @(
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneLocalTraining.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj') `
        -WallSeconds 7200 -PrerequisiteAnalysisId $analyses[0] -PrerequisiteNativeGateId $native `
        -RootBranch 'work/axone_timelearner/05-local-training' -ModuleWorkBranch 'work/axone_timelearner/05-local-training' `
        -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
}catch{
    $failure=$_;$short=$RootCommit.Substring(0,8)
    foreach($attempt in @(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})){
        $folder="$data\$($attempt.folder)\$($attempt.id)";if(!(Test-Path -LiteralPath $folder)){continue}
        $closed="$data\Seals\$($attempt.id)\pointer.archive.json"
        if(!(Test-Path -LiteralPath $closed)){
            & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $folder --role $attempt.role --seal-id $attempt.id
            if($LASTEXITCODE){throw 'Local training setup/build sealing failed'}
        }
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $closed
        if($LASTEXITCODE){throw 'Local training setup/build readback failed'}
    }
    throw $failure
}
