[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^managed-training-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$analysis="$control\Analyze-Server15ManagedTraining-v2.py";$seal="$control\Seal-Server15Attempt-managed-v14.py"
if((Get-FileHash -LiteralPath $analysis).Hash -ne '6E941EDED225C646DB68861857E361857538CBDDB6BE4452A5019DE672114040'){throw 'Analysis producer changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne '8ECE23E83F75BF9705FE69BBB67E67E63C772C5AFB074F339CC8C4AE96A495DA'){throw 'Archive adapter changed'}
$pointer="$data\Seals\$GateId\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(4)
$short=($GateId -split '-')[3];$smokeId=$GateId.Replace('-full-','-smoke-')
while(!(Test-Path -LiteralPath $pointer)){
    foreach($dependency in @(@{id="prepare-$short-01";field='entrypoint_completed'},@{id="build-$short-01";field='entrypoint_completed'},
                              @{id=$smokeId;field='native_checks_passed'})){
        $closed="$data\Seals\$($dependency.id)\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if($status.($dependency.field) -ne $true){throw "Managed analysis not started: terminal prerequisite failed: $($dependency.id)"}
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Managed full gate has not closed; no analysis started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-analysis-01"
& $python -I -S -B $analysis --data-root $data --archive-id $archive --gate-pointer $pointer `
  --archive-adapter $seal --archive-adapter-sha256 8ece23e83f75bf9705fe69bbb67e67e63c772c5afb074f339cc8c4ae96a495da `
  --auditor "$control\native_evidence-axone-v8.py" --auditor-sha256 6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c `
  --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Managed analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Managed analysis readback failed'}
if($analysisExit){throw 'Independent managed analysis failed and was preserved; no model repeated'}
