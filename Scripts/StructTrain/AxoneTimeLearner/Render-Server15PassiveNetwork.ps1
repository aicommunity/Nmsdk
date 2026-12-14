$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$recipeFile="$control\passive-network-figures-v1.json";$recipe=Get-Content $recipeFile -Raw | ConvertFrom-Json
if($recipe.kind -ne 'axone_passive_network_figure_recipe' -or $recipe.schema_version -ne 1){throw 'Passive figure recipe required'}
if((Get-FileHash "$control\unified-validation-dependencies-v1.json").Hash.ToLowerInvariant() -ne $recipe.native_dependencies_sha256){throw 'Native dependency declaration changed'}
$roles=@{}
foreach($entry in $recipe.entries){$path=Join-Path $control $entry.stage_file
    if((Get-FileHash $path).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Passive figure producer changed'}
    $roles[$entry.role]=@{path=$path;sha=$entry.sha256}}
$root=$recipe.native_source_commit;$short=$root.Substring(0,8);$gate=$recipe.source_gate
$cost="$data\Seals\native-probe-cost-full-$short-01-cost-analysis-01\pointer.archive.json"
if(!(Test-Path $cost) -or (Get-Content $cost -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Close the independent cost audit before this rendering'}
$sourceResult=Get-Content "$data\NativeChecks\$gate\result.json" -Raw | ConvertFrom-Json
if($sourceResult.source_commit -ne $root -or $sourceResult.native_checks_passed -ne $true){throw 'Matching closed source gate required'}
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe';$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$id="$gate-passive-figures-01";$output="$data\Experiments\$id";$seal=$roles['seal'].path;$producer=$roles['producer'].path
& $python -I -B $producer --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$gate\pointer.archive.json" `
    --archive-analysis-pointer "$data\Seals\$gate-archive-analysis-01\pointer.archive.json" `
    --readout-analysis-pointer "$data\Seals\$gate-readout-analysis-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $roles['seal'].sha `
    --archive-producer-sha256 $recipe.analysis_producer_sha256.archive --readout-producer-sha256 $recipe.analysis_producer_sha256.readout --output $output
$plotExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Passive figure producer did not leave a terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
Copy-Item -LiteralPath $recipeFile -Destination "$output\figure-recipe.json"
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Passive figure seal failed'}
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Passive figure readback failed'}
if($plotExit){throw 'Failed passive figure preserved; no model rerun'}
