$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$recipeFile="$control\independent-calibration-ea1789b8-v1.json";$recipe=Get-Content $recipeFile -Raw | ConvertFrom-Json
if($recipe.kind -ne 'axone_independent_calibration_continuation' -or $recipe.schema_version -ne 1){throw 'Continuation declaration required'}
if((Get-FileHash "$control\unified-validation-dependencies-v1.json").Hash.ToLowerInvariant() -ne $recipe.native_dependencies_sha256){throw 'Frozen native dependencies changed'}
$deps=Get-Content "$control\unified-validation-dependencies-v1.json" -Raw | ConvertFrom-Json;$roles=@{}
foreach($entry in $deps.entries){$file=Join-Path $control $entry.stage_file
    if((Get-FileHash $file).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Changed continuation dependency: $($entry.role)"}
    $roles[$entry.role]=@{path=$file;sha=$entry.sha256}}
$seal=$roles['seal'].path;$sealSha=$roles['seal'].sha;$root=$recipe.native_source_commit;$short=$root.Substring(0,8)
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
foreach($id in $recipe.prerequisites){
    $pointer="$data\Seals\$id\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw "Prerequisite integrity failed: $id"}
    $status=(Get-Content $pointer -Raw | ConvertFrom-Json).status
    if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
       ($status.role -eq 'analysis' -and $status.analysis_complete -ne $true)){throw 'Successful independent prerequisites required'}
}
$summaryId="calibration-independent-$short-01";$summary="$data\Experiments\$summaryId"
if(Test-Path $summary){throw 'Continuation invocation already exists'}
$null=New-Item -ItemType Directory -Path $summary
Copy-Item -LiteralPath $PSCommandPath -Destination "$summary\controller-producer.ps1"
Copy-Item -LiteralPath $recipeFile -Destination "$summary\continuation-recipe.json"
$complete=$false;$failure=$null
try{
    $existing=$roles['existing_controller'].path
    & $existing -RootCommit $root -StudyId 'threshold-calibration' -ProtocolFile 'P6-threshold-calibration-v2.json' `
        -SmokeCase 'AxoneCalibrationCheck.SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation' -WallSeconds 7200
    $gate="threshold-calibration-full-$short-01";$failed=@()
    foreach($role in @('calibration','learned','archive','readout','probe')){
        $id="$gate-$role-analysis-01";$output="$data\Experiments\$id"
        $arguments=@('-I','-S','-B',$roles[$role].path,'--data-root',$data,'--archive-id',$archive,
            '--gate-pointer',"$data\Seals\$gate\pointer.archive.json",'--archive-adapter',$seal,'--archive-adapter-sha256',$sealSha,'--output',$output)
        if($role -in @('calibration','learned','probe')){$arguments+=@('--auditor',$roles['primary_auditor'].path,'--auditor-sha256',$roles['primary_auditor'].sha)}
        if($role -in @('calibration','learned')){$arguments+=@('--managed-helper',$roles['managed'].path,'--managed-helper-sha256',$roles['managed'].sha)}
        if($role -in @('calibration','learned','archive')){$arguments+=@('--readout-helper',$roles['readout'].path,'--readout-helper-sha256',$roles['readout'].sha)}
        if($role -eq 'calibration'){$arguments+=@('--learned-helper',$roles['learned'].path,'--learned-helper-sha256',$roles['learned'].sha)}
        & $python @arguments;$analysisExit=$LASTEXITCODE
        if(!(Test-Path "$output\result.json")){throw 'Continuation analysis has no terminal record'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
        if($LASTEXITCODE){throw 'Continuation analysis sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
        if($LASTEXITCODE){throw 'Continuation analysis readback failed'}
        if($analysisExit){$failed+=$id}
    }
    if($failed.Count){throw ('Failed independent analyses preserved: '+($failed -join ', '))};$complete=$true
}catch{$failure=$_.ToString()}
finally{
    @{kind='axone_unified_validation_summary';schema_version=1;analysis_complete=$complete;scientific_verdict=$null;
      native_source_commit=$root;error=$failure;full_goal_complete=$false;
      scope='Independent frozen calibration continued after a pre-observation performance-fixture ID error. No cost attempt was retried or promoted.'} |
      ConvertTo-Json -Depth 4 | Set-Content "$summary\result.json" -Encoding UTF8
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $summary --role analysis --seal-id $summaryId
    if($LASTEXITCODE){throw 'Continuation summary sealing failed'}
}
if(!$complete){throw $failure}
