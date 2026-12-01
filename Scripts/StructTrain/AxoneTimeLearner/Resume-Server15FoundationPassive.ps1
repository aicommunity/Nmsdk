[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$data='E:\Nmsdk-AxoneTimeLearner-Data';$sdk='C:\Projects\nmsdk-axone-sdks\6d672d96';$control='C:\Projects\nmsdk-axone-control'
$seal="$control\Seal-Server15Attempt-foundation-v2.py";$sha='8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
if((Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $sha){throw 'Frozen archive adapter changed'}
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py";$helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant()
$id='foundation-full-6d672d96-01-passive-analysis-01';$output="$data\Experiments\$id";$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
if((Test-Path -LiteralPath $output) -or (Test-Path -LiteralPath "$data\Seals\$id")){throw 'Fresh passive analysis namespace required'}
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15PassiveTransfer.py" `
    --combined-foundation --data-root $data --archive-id $archive `
    --gate-pointer "$data\Seals\foundation-full-6d672d96-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $sha --gate-helper $helper --gate-helper-sha256 $helperSha --output $output
$code=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Passive audit has no terminal record'}
Copy-Item -LiteralPath "$control\Validate-Server15FoundationIntegration-v2.ps1" -Destination "$output\controller-producer.ps1"
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\passive-resume-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Passive audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Passive audit readback failed'}
exit $code
