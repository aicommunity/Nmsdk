[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9-]+$')][string]$PrerequisiteAnalysisId,
      [ValidatePattern('^P2-managed-training-v[0-9]+\.json$')][string]$ProtocolFile='P2-managed-training-v3.json')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$control='C:\Projects\nmsdk-axone-control';$controller="$control\Validate-Server15NativeStudy-v3.ps1"
if((Get-FileHash -LiteralPath $controller).Hash -ne 'BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'){throw 'Native controller changed'}
try{
    & $controller -RootCommit $RootCommit -StudyId 'managed-training' -ProtocolFile $ProtocolFile `
      -SmokeCase 'AxoneManagedTrainingCheck.CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification' `
      -PreflightTargets @(
        'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneManagedTraining.cpp.obj',
        'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj',
        'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneNativeProbe.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj') `
      -WallSeconds 3600 -PrerequisiteAnalysisId $PrerequisiteAnalysisId -PrerequisiteNativeGateId 'external-probe-full-40f8a44b-01' `
      -RootBranch 'work/axone_timelearner/03-managed-search' -ModuleWorkBranch 'work/axone_timelearner/03-managed-search' `
      -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
}catch{
    $failure=$_;$short=$RootCommit.Substring(0,8);$data='E:\Nmsdk-AxoneTimeLearner-Data';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
    $python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$seal="$control\Seal-Server15Attempt-profile-v8.py"
    if((Get-FileHash -LiteralPath $seal).Hash -ne 'C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'){throw 'Archive adapter changed'}
    foreach($attempt in @(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})){
        if(!(Test-Path -LiteralPath "$data\$($attempt.folder)\$($attempt.id)")){continue}
        try{
            $pointer="$data\Seals\$($attempt.id)\pointer.archive.json"
            if(!(Test-Path -LiteralPath $pointer)){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\$($attempt.folder)\$($attempt.id)" --role $attempt.role --seal-id $attempt.id
                if($LASTEXITCODE){throw 'Terminal attempt sealing failed'}
            }
            & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
            if($LASTEXITCODE){throw 'Terminal attempt readback failed'}
        }catch{Write-Warning $_}
    }
    throw $failure
}
