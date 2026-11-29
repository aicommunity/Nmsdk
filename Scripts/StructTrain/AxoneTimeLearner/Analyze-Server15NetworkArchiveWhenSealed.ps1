[CmdletBinding()]
param([ValidatePattern('^network-archive-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='network-archive-full-046177e7-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Analyze-Server15NetworkArchive-v1.py";$seal="$control\Seal-Server15Attempt-network-archive-v21.py"
$helper="$control\Analyze-Server15NativeReadout-v1.py"
foreach($entry in @(
    @{path=$producer;sha='90DADC8352A073450466D321687ABB1AE854446B111F43FBCA30231C0BC3EB9C'},
    @{path=$seal;sha='EC7CBA6E99FC71AC70FCCA414B61C1E68F9663B03C5D019ADD1121EFA0FCE3B9'},
    @{path=$helper;sha='C414523D420ACA8F1C20E4A65E5D6D972A44899913EA0CA3DB5FC38CF2FBB130'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Network archive analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2];$deadline=[DateTime]::UtcNow.AddHours(8)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior archive attempt failed: $id. No independent analysis was started."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Network archive gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-analysis-01";$output="$data\Experiments\$id"
& $python -I -S -B $producer --data-root $data --archive-id $archive --gate-pointer $pointer --archive-adapter $seal `
    --archive-adapter-sha256 ec7cba6e99fc71ac70fcca414b61c1e68f9663b03c5d019add1121efa0fce3b9 `
    --readout-helper $helper --readout-helper-sha256 c414523d420aca8f1c20e4a65e5d6d972a44899913ea0ca3db5fc38cf2fbb130 --output $output
$analysisExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Network archive analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Network archive analysis readback failed'}
if($analysisExit){throw 'Failed network archive analysis preserved; no model rerun'}
