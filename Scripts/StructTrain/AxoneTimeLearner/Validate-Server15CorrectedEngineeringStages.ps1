[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [ValidatePattern('^[a-z0-9-]+\.json$')][string]$ResumeRecipeFile)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$short=$RootCommit.Substring(0,8)
$dependencyPath="$control\unified-validation-dependencies-v2.json";$dependencies=Get-Content $dependencyPath -Raw | ConvertFrom-Json
if($dependencies.kind -ne 'axone_unified_validation_dependencies' -or $dependencies.schema_version -ne 1){throw 'Corrected dependency declaration required'}
$roles=@{}
foreach($entry in $dependencies.entries){$path=Join-Path $control $entry.stage_file
    if((Get-FileHash $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Changed corrected-stage dependency: $($entry.role)"}
    $roles[$entry.role]=@{path=$path;sha=$entry.sha256}}
$seal=$roles['seal'].path;$sealSha=$roles['seal'].sha
$resume=$null;$resumePath=$null
if($ResumeRecipeFile){
    $resumePath=Join-Path $control $ResumeRecipeFile;$resume=Get-Content $resumePath -Raw | ConvertFrom-Json
    if($resume.kind -ne 'axone_corrected_analysis_continuation' -or $resume.native_source_commit -ne $RootCommit -or
       (Get-FileHash $dependencyPath).Hash.ToLowerInvariant() -ne $resume.native_dependencies_sha256){throw 'Matching frozen analysis continuation required'}
    foreach($entry in $resume.entries){$path=Join-Path $control $entry.stage_file
        if((Get-FileHash $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Continuation dependency changed'}
        if($entry.role -eq 'calibration'){$roles['calibration']=@{path=$path;sha=$entry.sha256}}}
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$prerequisites=@('aux-integrated-init-01','aux-probe-cost-input-id-01','aux-probe-cost-input-id-01-cost-analysis-01')
if($resume){$prerequisites+=@($resume.prerequisites)}
foreach($id in $prerequisites){
    $pointer="$data\Seals\$id\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Corrected-stage prerequisite readback failed'}
    $status=(Get-Content $pointer -Raw | ConvertFrom-Json).status
    if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
       ($status.role -eq 'analysis' -and $status.analysis_complete -ne $true)){throw 'Successful auxiliary prerequisite required; still not full SDK acceptance'}
}
$summaryId=if($resume){$resume.summary_id}else{"corrected-engineering-$short-01"};$summary="$data\Experiments\$summaryId"
if(Test-Path $summary){throw 'Fresh corrected-stage identity required'}
$null=New-Item -ItemType Directory -Path $summary
Copy-Item -LiteralPath $PSCommandPath -Destination "$summary\controller-producer.ps1"
Copy-Item -LiteralPath $dependencyPath -Destination "$summary\dependencies.json"
if($resume){Copy-Item -LiteralPath $resumePath -Destination "$summary\continuation-recipe.json"}
$complete=$false;$failure=$null;$completed=@()
function Analyze-ClosedCorrectedGate([string]$GateId,[string[]]$AnalysisRoles,[string]$AttemptSuffix='01'){
    $failed=@()
    foreach($role in $AnalysisRoles){
        $id="$GateId-$role-analysis-$AttemptSuffix";$output="$data\Experiments\$id"
        $arguments=@('-I','-S','-B',$roles[$role].path,'--data-root',$data,'--archive-id',$archive,
            '--gate-pointer',"$data\Seals\$GateId\pointer.archive.json",'--archive-adapter',$seal,'--archive-adapter-sha256',$sealSha,'--output',$output)
        if($role -in @('calibration','learned','probe')){$arguments+=@('--auditor',$roles['primary_auditor'].path,'--auditor-sha256',$roles['primary_auditor'].sha)}
        if($role -in @('calibration','learned')){$arguments+=@('--managed-helper',$roles['managed'].path,'--managed-helper-sha256',$roles['managed'].sha)}
        if($role -in @('calibration','learned','archive')){$arguments+=@('--readout-helper',$roles['readout'].path,'--readout-helper-sha256',$roles['readout'].sha)}
        if($role -eq 'calibration'){$arguments+=@('--learned-helper',$roles['learned'].path,'--learned-helper-sha256',$roles['learned'].sha)}
        if($role -eq 'cost'){$arguments+=@('--reference-pointer',"$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json")}
        & $python @arguments;$analysisExit=$LASTEXITCODE
        if(!(Test-Path "$output\result.json")){throw 'Corrected analysis has no terminal result'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        if($resume){Copy-Item -LiteralPath $resumePath -Destination "$output\continuation-recipe.json"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
        if($LASTEXITCODE){throw 'Corrected analysis sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
        if($LASTEXITCODE){throw 'Corrected analysis readback failed'}
        if($analysisExit){$failed+=$id}
    }
    if($failed.Count){throw ('Failed independent analyses preserved: '+($failed -join ', '))}
}
try{
    if($resume){
        Analyze-ClosedCorrectedGate "threshold-calibration-full-$short-01" @('calibration') $resume.calibration_analysis_suffix
        $completed+='calibration63'
    }else{
    & $roles['native_controller'].path -RootCommit $RootCommit -StudyId 'threshold-calibration' -ProtocolFile 'P6-threshold-calibration-v3.json' `
        -SmokeCase 'AxoneCalibrationCheck.IntegratedComparatorIsNotReplacedByItsRawInput' -PreflightTargets @(
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedPilot.cpp.obj') `
        -WallSeconds 7200 -PrerequisiteAnalysisId 'local-training-full-ea1789b8-01-local-analysis-01' `
        -PrerequisiteNativeGateId 'local-training-full-ea1789b8-01' `
        -RootBranch 'work/axone_timelearner/07-threshold-calibration' -ModuleWorkBranch 'work/axone_timelearner/07-threshold-calibration' `
        -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
    Analyze-ClosedCorrectedGate "threshold-calibration-full-$short-01" @('calibration','learned','archive','readout','probe');$completed+='calibration63'
    }
    & $roles['existing_controller'].path -RootCommit $RootCommit -StudyId 'native-probe-cost' -ProtocolFile 'P2-native-probe-cost-v3.json' `
        -SmokeCase 'AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork' -WallSeconds 1800
    Analyze-ClosedCorrectedGate "native-probe-cost-full-$short-01" @('cost');$completed+='cost13';$complete=$true
}catch{$failure=$_.ToString()}
finally{
    @{kind='axone_unified_validation_summary';schema_version=1;analysis_complete=$complete;scientific_verdict=$null;
      native_source_commit=$RootCommit;completed_stages=$completed;error=$failure;full_goal_complete=$false;
      scope='Clean SDK validation of the explicit new-child initialization and input-tag fixture corrections. Original failed groups and auxiliary evidence remain separate.'} |
      ConvertTo-Json -Depth 4 | Set-Content "$summary\result.json" -Encoding UTF8
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $summary --role analysis --seal-id $summaryId
    if($LASTEXITCODE){throw 'Corrected-stage summary sealing failed'}
}
if(!$complete){throw $failure}
