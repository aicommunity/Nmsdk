[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
& git --version
if($LASTEXITCODE){throw 'Declared Git executable unavailable for source closure'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$seal="$control\Seal-Server15Attempt-common-conditions-v2.py"
$sealSha='03195856db4428d069d052d7e07a55d7eea12bc47ec0f10189f2420202558713'
if((Get-FileHash $seal).Hash.ToLowerInvariant() -ne $sealSha){throw 'Common conditions archive adapter changed'}
$sdk='C:\Projects\nmsdk-axone-sdks\89d084b1';$id='common-conditions-full-89d084b1-01'
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
# The source and native processes are already closed. This controller never builds or runs a model.
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Closed native input readback failed'}
if((Get-Content "$data\Seals\$id\pointer.archive.json" -Raw | ConvertFrom-Json).status.native_checks_passed -ne $true){throw 'Successful native source required'}
foreach($prior in @("$id-input-analysis-preflight-01","$id-input-analysis-02")){
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$prior\pointer.archive.json"
    if($LASTEXITCODE){throw 'Previous failed analysis readback failed'}
}
foreach($audit in @(@{script='Analyze-Server15CommonInputCorpus.py';suffix='input-analysis-03'},
                     @{script='Analyze-Server15ReceiverKernel.py';suffix='kernel-analysis-01'})){
    $analysisId="$id-$($audit.suffix)";$output="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\$($audit.script)" `
        --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path "$output\result.json")){throw 'Independent common conditions continuation has no terminal record'}
    Copy-Item $PSCommandPath "$output\controller-producer.ps1"
    Copy-Item "$control\common-conditions-analysis-continuation-v2.json" "$output\continuation-recipe.json"
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'Common conditions audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE){throw 'Common conditions audit readback failed'}
    if($analysisExit){throw 'Independent common conditions audit failed; model data preserved'}
}
