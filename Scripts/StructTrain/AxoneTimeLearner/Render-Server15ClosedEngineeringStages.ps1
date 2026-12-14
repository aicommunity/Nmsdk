[CmdletBinding()]
param([ValidatePattern('^closed-engineering-figures-v[0-9]+\.json$')][string]$RecipeFile='closed-engineering-figures-v1.json')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$recipePath=Join-Path $control $RecipeFile;$recipe=Get-Content $recipePath -Raw | ConvertFrom-Json
if($recipe.kind -ne 'axone_closed_engineering_figure_recipe' -or $recipe.schema_version -ne 1){throw 'Explicit continuation figure recipe required'}
$roles=@{}
foreach($entry in $recipe.entries){$path=Join-Path $control $entry.stage_file
    if((Get-FileHash $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Changed figure dependency: $($entry.role)"}
    $roles[$entry.role]=@{path=$path;sha=$entry.sha256}}
$seal=$roles['seal'].path;$sealSha=$roles['seal'].sha
$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
# A successful preliminary cost audit closes the timing measurement. It does not accept the failed original group.
foreach($id in $recipe.prerequisites){
    $pointer="$data\Seals\$id\pointer.archive.json"
    & $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw "Prerequisite integrity failed: $id"}
    $status=(Get-Content $pointer -Raw | ConvertFrom-Json).status
    if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
       ($status.role -eq 'analysis' -and $status.analysis_complete -ne $true)){throw 'Successful closed figure prerequisites required'}
}
$lock=[IO.File]::Open("$data\Locks\native-worker.lock",[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::ReadWrite)
$locked=$false
try{
    $lock.Lock(0,1);$locked=$true
    & $python -I -B -c "import matplotlib; assert matplotlib.__version__=='3.10.7'; print('Closed engineering renderer ready; no model executed')"
    if($LASTEXITCODE){throw 'Figure renderer unavailable'}
    foreach($view in $recipe.views){
        $id=$view.output_id;$output="$data\Experiments\$id";$gate=$view.gate_id
        $nativeResult=Get-Content "$data\NativeChecks\$gate\result.json" -Raw | ConvertFrom-Json
        $sourceCommit=$nativeResult.source_commit;if(!$sourceCommit){$sourceCommit=$nativeResult.base_source_commit}
        if($sourceCommit -ne $recipe.native_source_commit){throw 'Figure native source commit differs from declaration'}
        $arguments=@('-I','-B',$roles[$view.role].path,'--data-root',$data,'--archive-id',$archive,
            '--gate-pointer',"$data\Seals\$gate\pointer.archive.json",'--archive-adapter',$seal,'--archive-adapter-sha256',$sealSha,'--output',$output)
        if($view.role -eq 'passive'){
            $arguments+=@('--archive-analysis-pointer',"$data\Seals\$gate-archive-analysis-01\pointer.archive.json",
                '--readout-analysis-pointer',"$data\Seals\$gate-readout-analysis-01\pointer.archive.json",
                '--archive-producer-sha256',$recipe.analysis_producer_sha256.archive,'--readout-producer-sha256',$recipe.analysis_producer_sha256.readout)
        }else{
            $arguments+=@('--analysis-pointer',"$data\Seals\$($view.analysis_id)\pointer.archive.json",
                '--analysis-producer-sha256',$recipe.analysis_producer_sha256.($view.role))
            if($view.role -eq 'cost' -and $view.auxiliary_profile -ne $false){$arguments+='--auxiliary-profile'}
        }
        & $python @arguments;$plotExit=$LASTEXITCODE
        if(!(Test-Path "$output\result.json")){throw 'Figure producer did not leave a terminal record'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        Copy-Item -LiteralPath $recipePath -Destination "$output\figure-recipe.json"
        & $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
        if($LASTEXITCODE){throw 'Figure sealing failed'}
        & $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
        if($LASTEXITCODE){throw 'Figure readback failed'}
        if($plotExit){throw 'Failed figure preserved; no model rerun'}
    }
}finally{if($locked){$lock.Unlock(0,1)};$lock.Dispose()}
