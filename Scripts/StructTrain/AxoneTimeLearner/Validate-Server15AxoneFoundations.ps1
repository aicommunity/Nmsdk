[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [string]$PrerequisiteAnalysisId='',
      [switch]$SkipRecoveryAlternative)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$seal="$control\Seal-Server15Attempt-profile-v8.py"
$controller="$control\Validate-Server15NativeStudy-v2.ps1"
if((Get-FileHash -LiteralPath $controller).Hash -ne 'BE7C0EE51BD3E230CE327D9B12BE1E8957D15671A119867A02B94175C282662C'){throw 'Native controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne 'C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'){throw 'Archive adapter changed'}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
function Close-Evidence([string]$Id,[string]$Folder,[string]$Role){
    if(!(Test-Path -LiteralPath "$data\$Folder\$Id")){return}
    $pointer="$data\Seals\$Id\pointer.archive.json"
    if(!(Test-Path -LiteralPath $pointer)){
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\$Folder\$Id" --role $Role --seal-id $Id
        if($LASTEXITCODE){throw "Evidence sealing failed: $Id"}
    }
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw "Evidence readback failed: $Id"}
}
try{
    # The first study owns the single fresh SDK/build. It waits for the ongoing
    # shared-verification gate; neither its sources nor runtime are changed.
    & $controller -RootCommit $RootCommit -StudyId 'receiver-edit' -ProtocolFile 'P2-receiver-edit-v3.json' `
      -SmokeCase 'AxoneReceiverEdit.SynapseCountEditPreservesSharedSourceOtherReceiverAndFixedReference' `
      -PreflightTargets @(
        'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneReceiverEdit.cpp.obj',
        'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneNativeProbe.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneReceiverEdit.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneBurstDiagnostic.cpp.obj') `
      -WallSeconds 1800 -PrerequisiteAnalysisId $PrerequisiteAnalysisId -PrerequisiteNativeGateId 'measured-verification-full-e39490ff-01'
    foreach($study in @(
      @{id='external-probe';protocol='P2-external-probe-v4.json';smoke='AxoneNativeProbeCheck.CapturesCompletePacketsAndMeasuredWavesWithoutRoutingOrOwnershipEdits'},
      @{id='recovery-alternative';protocol='P1-recovery-alternative-screen-v1.json';smoke='P1RecoveryAlternative/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/NAxoneChain_f20000_n3_single'})){
        if($SkipRecoveryAlternative -and $study.id -eq 'recovery-alternative'){continue}
        foreach($scope in @('smoke','full')){
            $id="$($study.id)-$scope-$short-01"
            $arguments=@('-I','-S','-B',"$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py",
              '--source-root',$sdk,'--runtime',$runtime,'--cache',"$build\CMakeCache.txt",'--protocol',
              "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$($study.protocol)",
              '--data-root',$data,'--output',"$data\NativeChecks\$id",'--archive-id',$archive,'--expected-root-commit',$RootCommit,
              '--partition','all','--wall-seconds','1800','--memory-bytes','2147483648')
            if($scope -eq 'smoke'){$arguments+=@('--case-id',$study.smoke)}
            & $python @arguments;$gateExit=$LASTEXITCODE
            Close-Evidence $id 'NativeChecks' 'native'
            if($gateExit){throw "Native failure preserved; later studies were not started: $id"}
        }
    }
}catch{
    $failure=$_
    # Entry points have returned: preserve terminal failures, but never invent
    # closure for a running/uncaptured native Job or incomplete build entrypoint.
    foreach($attempt in @(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})){
        try{Close-Evidence $attempt.id $attempt.folder $attempt.role}catch{Write-Warning $_}
    }
    throw $failure
}
