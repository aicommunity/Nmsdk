[CmdletBinding()]
param([ValidatePattern('^auxiliary-calculation-logging-v[0-9]+\.json$')][string]$RecipeFile='auxiliary-calculation-logging-v3.json')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$recipePath=Join-Path $control $RecipeFile;$recipe=Get-Content $recipePath -Raw | ConvertFrom-Json;$roles=@{}
foreach($entry in $recipe.analysis_dependencies){$path=Join-Path $control $entry.stage_file
    if((Get-FileHash $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Logging analysis dependency changed'}
    $roles[$entry.role]=@{path=$path;sha=$entry.sha256}}
$seal=$roles['seal'].path
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
foreach($id in $recipe.prerequisites){
    $pointer="$data\Seals\$id\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Close and verify the clean SDK before the logging diagnostic'}
    $status=(Get-Content $pointer -Raw | ConvertFrom-Json).status
    if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
       ($status.role -eq 'analysis' -and $status.analysis_complete -ne $true)){throw 'Successful clean SDK prerequisites required'}
}
# No compiler/model/rendering overlap: the relinker and its owned native job
# acquire the common worker lock. Invoke this foreground controller serially.
& "$control\Run-Server15AuxiliaryStudy-v1.ps1" -RecipeFile $RecipeFile
$gate=$recipe.id;$gatePointer="$data\Seals\$gate\pointer.archive.json"
if((Get-Content $gatePointer -Raw | ConvertFrom-Json).status.native_checks_passed -ne $true){throw 'Failed logging diagnostic preserved'}
$id="$gate-cost-analysis-01";$output="$data\Experiments\$id"
& $python -I -S -B $roles['producer'].path --data-root $data --archive-id $archive --gate-pointer $gatePointer `
    --reference-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $roles['seal'].sha `
    --cost-helper $roles['helper'].path --cost-helper-sha256 $roles['helper'].sha --logging-contrast --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Logging analysis left no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
Copy-Item -LiteralPath $recipePath -Destination "$output\logging-recipe.json"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Logging analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE -or $analysisExit){throw 'Logging analysis failure preserved'}
