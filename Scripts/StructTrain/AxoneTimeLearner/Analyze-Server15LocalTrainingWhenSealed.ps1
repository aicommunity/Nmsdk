[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^local-training-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Analyze-Server15LocalTraining-v1.py";$seal="$control\Seal-Server15Attempt-local-training-v22.py"
$auditor="$control\native_evidence-axone-v8.py"
foreach($entry in @(
    @{path=$producer;sha='9D67572D131155231C514124C1441A022333455E7540FFD968804B40A0DF5C44'},
    @{path=$seal;sha='92A5701DD90118B61005BD18C7C39A12A0DCDA814D846A0420A6D85747D01C40'},
    @{path=$auditor;sha='6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Local training analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2];$deadline=[DateTime]::UtcNow.AddHours(12)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior local attempt failed: $id. No independent analysis was started."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Local training gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-analysis-01";$output="$data\Experiments\$id"
& $python -I -S -B $producer --data-root $data --archive-id $archive --gate-pointer $pointer `
    --archive-adapter $seal --archive-adapter-sha256 '92a5701dd90118b61005bd18c7c39a12a0dcda814d846a0420a6d85747d01c40' `
    --auditor $auditor --auditor-sha256 '6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c' --output $output
$analysisExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Local training analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Local training analysis readback failed'}
if($analysisExit){throw 'Local training analysis failed; preserved attempt requires review'}
