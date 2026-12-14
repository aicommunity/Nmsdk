[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$short=$RootCommit.Substring(0,8)
$dependencies=Get-Content "$control\unified-validation-dependencies-v1.json" -Raw | ConvertFrom-Json
if($dependencies.kind -ne 'axone_unified_validation_dependencies' -or $dependencies.schema_version -ne 1){throw 'Dependency declaration required'}
$roles=@{}
foreach($entry in $dependencies.entries){
    $path=Join-Path $control $entry.stage_file
    if((Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Changed dependency: $($entry.role)"}
    if($roles.ContainsKey($entry.role)){throw 'Duplicate dependency role'};$roles[$entry.role]=@{path=$path;sha=$entry.sha256}
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$seal=$roles['seal'].path;$sealSha=$roles['seal'].sha;$native=$roles['native_controller'].path;$existing=$roles['existing_controller'].path
$summaryId="unified-validation-$short-01";$summary="$data\Experiments\$summaryId"
if(Test-Path -LiteralPath $summary){throw 'Unified invocation already exists'}
$null=New-Item -ItemType Directory -Path $summary
Copy-Item -LiteralPath $PSCommandPath -Destination "$summary\controller-producer.ps1"
Copy-Item -LiteralPath "$control\unified-validation-dependencies-v1.json" -Destination "$summary\dependencies.json"
@{root_commit=$RootCommit;started_utc=[DateTime]::UtcNow.ToString('o');producer_sha256=(Get-FileHash $PSCommandPath).Hash} |
    ConvertTo-Json | Set-Content "$summary\invocation.json" -Encoding UTF8
$completed=@();$pipelineComplete=$false;$failureMessage=$null
function Analyze-ClosedGate([string]$GateId,[string[]]$AnalysisRoles){
    $failed=@()
    foreach($role in $AnalysisRoles){
        $id="$GateId-$role-analysis-01";$output="$data\Experiments\$id";$pointer="$data\Seals\$GateId\pointer.archive.json"
        $arguments=@('-I','-S','-B',$roles[$role].path,'--data-root',$data,'--archive-id',$archive,'--gate-pointer',$pointer,
            '--archive-adapter',$seal,'--archive-adapter-sha256',$sealSha,'--output',$output)
        if($role -in @('local','probe','learned','calibration')){$arguments+=@('--auditor',$roles['primary_auditor'].path,'--auditor-sha256',$roles['primary_auditor'].sha)}
        if($role -in @('learned','calibration')){$arguments+=@('--managed-helper',$roles['managed'].path,'--managed-helper-sha256',$roles['managed'].sha)}
        if($role -in @('archive','learned','calibration')){$arguments+=@('--readout-helper',$roles['readout'].path,'--readout-helper-sha256',$roles['readout'].sha)}
        if($role -eq 'calibration'){$arguments+=@('--learned-helper',$roles['learned'].path,'--learned-helper-sha256',$roles['learned'].sha)}
        if($role -eq 'cost'){$arguments+=@('--reference-pointer',"$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json")}
        & $python @arguments;$analysisExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$output\result.json")){throw "Analysis did not produce a terminal record: $role"}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
        if($LASTEXITCODE){throw "Analysis seal failed: $id"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
        if($LASTEXITCODE){throw "Analysis readback failed: $id"}
        if($analysisExit){$failed+=$id}
    }
    if($failed.Count){throw ('Failed analyses preserved: '+($failed -join ', '))}
}
try{
    & $native -RootCommit $RootCommit -StudyId 'network-archive' -ProtocolFile 'P6-network-archive-v4.json' `
        -SmokeCase 'NativeImageRestSnapshot.LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition' `
        -PreflightTargets @(
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/CandidateWindowRuntimePlan.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneNativeProbe.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneLocalTraining.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneRecognitionCapture.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneThresholdCalibration.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedPilot.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_CandidateWindowDeclarations.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj') `
        -WallSeconds 7200 -PrerequisiteAnalysisId 'uniform-node-profile-full-ec479435-01-analysis-01' `
        -PrerequisiteNativeGateId 'uniform-node-profile-full-ec479435-01' `
        -RootBranch 'work/axone_timelearner/07-threshold-calibration' -ModuleWorkBranch 'work/axone_timelearner/07-threshold-calibration' `
        -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
    Analyze-ClosedGate "network-archive-full-$short-01" @('archive','readout','probe');$completed+='archive47'
    & $existing -RootCommit $RootCommit -StudyId 'qt-json-immutability' -ProtocolFile 'P6-qt-json-immutability-v1.json' `
        -SmokeCase 'NativeImageRestSnapshot.LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition' -WallSeconds 600
    $completed+='json13'
    & $existing -RootCommit $RootCommit -StudyId 'local-training' -ProtocolFile 'P5-local-training-v2.json' `
        -SmokeCase 'AxoneLocalPhysicalCheck.PhysicalTeacherUpdatesOnlyThePrivateNonreferenceDelay' -WallSeconds 7200
    Analyze-ClosedGate "local-training-full-$short-01" @('local');$completed+='local53'
    & $existing -RootCommit $RootCommit -StudyId 'native-probe-cost' -ProtocolFile 'P2-native-probe-cost-v2.json' `
        -SmokeCase 'AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork' -WallSeconds 1800
    Analyze-ClosedGate "native-probe-cost-full-$short-01" @('cost');$completed+='cost13'
    & $existing -RootCommit $RootCommit -StudyId 'threshold-calibration' -ProtocolFile 'P6-threshold-calibration-v2.json' `
        -SmokeCase 'AxoneCalibrationCheck.SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation' -WallSeconds 7200
    Analyze-ClosedGate "threshold-calibration-full-$short-01" @('calibration','learned','archive','readout','probe');$completed+='calibration63'
    $pipelineComplete=$true
}catch{
    $failureMessage=$_.ToString()
    foreach($attempt in @(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})){
        $folder="$data\$($attempt.folder)\$($attempt.id)"
        if((Test-Path -LiteralPath $folder) -and !(Test-Path -LiteralPath "$data\Seals\$($attempt.id)\pointer.archive.json")){
            & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $folder --role $attempt.role --seal-id $attempt.id
            if($LASTEXITCODE){throw "Failed setup/build could not be sealed: $($attempt.id)"}
        }
    }
}finally{
    @{kind='axone_unified_validation_summary';schema_version=1;analysis_complete=$pipelineComplete;scientific_verdict=$null;
      root_commit=$RootCommit;completed_stages=$completed;error=$failureMessage;full_goal_complete=$false;
      scope='Coordinator summary only; native jobs retain their own captured process provenance. Figure QA, full scientific matrices and final acceptance remain separate.'} |
      ConvertTo-Json -Depth 5 | Set-Content "$summary\result.json" -Encoding UTF8
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $summary --role analysis --seal-id $summaryId
    if($LASTEXITCODE){throw 'Unified controller summary could not be sealed'}
}
if(!$pipelineComplete){throw $failureMessage}
