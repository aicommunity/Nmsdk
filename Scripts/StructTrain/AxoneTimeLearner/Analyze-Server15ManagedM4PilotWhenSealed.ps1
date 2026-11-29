[CmdletBinding()]
param([ValidatePattern('^managed-m4-pilot-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='managed-m4-pilot-full-14abb298-01',
      [ValidatePattern('^analysis-[0-9]+$')][string]$AnalysisSuffix='analysis-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$producer="$control\Analyze-Server15ManagedM4Pilot-v2.py";$seal="$control\Seal-Server15Attempt-managed-figures-v16.py"
$auditor="$control\native_evidence-axone-v8.py"
if((Get-FileHash -LiteralPath $producer).Hash -ne 'E6631C98064063DB5AE1E9E1C1BBB3AF52690CD2CBA446C50954D1079D120F2E'){throw 'M4 analysis changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne '85D4995BC8EF39CD46AA4D34EE030D3A85EA1F31BD7DBB32F92070D425FB940F'){throw 'Archive adapter changed'}
if((Get-FileHash -LiteralPath $auditor).Hash -ne '6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'){throw 'Primary auditor changed'}
$pointer="$data\Seals\$GateId\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(8)
$short=($GateId -split '-')[-2];$smoke=$GateId.Replace('-full-','-smoke-')
while(!(Test-Path -LiteralPath $pointer)){
    foreach($entry in @(@{id=$smoke;field='native_checks_passed'},@{id="build-$short-01";field='entrypoint_completed'},@{id="prepare-$short-01";field='entrypoint_completed'})){
        $terminal="$data\Seals\$($entry.id)\pointer.archive.json"
        if(Test-Path -LiteralPath $terminal){
            $status=(Get-Content -LiteralPath $terminal -Raw | ConvertFrom-Json).status
            if($status.($entry.field) -ne $true){throw "Prior terminal attempt failed: $($entry.id). No M4 audit was started."}
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'The declared M4 gate did not close; no audit was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-$AnalysisSuffix"
& $python -I -S -B $producer --data-root $data --gate-pointer $pointer --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
  --archive-adapter $seal --archive-adapter-sha256 85d4995bc8ef39cd46aa4d34ee030d3a85ea1f31bd7dbb32f92070d425fb940f `
  --auditor $auditor --auditor-sha256 6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c `
  --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'M4 analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'M4 analysis readback failed'}
if($analysisExit){throw 'Failed M4 audit preserved; no physical model rerun'}
