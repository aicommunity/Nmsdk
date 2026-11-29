[CmdletBinding()]
param([string]$GateId='recovery-followup-full-e275cdf7-01',[string]$AnalysisSuffix='analysis-01')
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060' -or $GateId -notmatch '^recovery-(followup|alternative|confirmation|convergence)-full-[0-9a-f]{8}-[0-9]+$' -or
   $AnalysisSuffix -notmatch '^analysis-[0-9]+$'){throw 'Invalid server or attempt identity'}
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$analysis="$control\Analyze-Server15RecoveryFollowup-v4.py"
$seal="$control\Seal-Server15Attempt-followup-v9.py"
if((Get-FileHash $analysis -Algorithm SHA256).Hash -ne '74D0465E01786379589C0AF9CFAB181F523902538804CEDEDA7B98A3FE71875F'){throw 'Analysis producer changed'}
if((Get-FileHash $seal -Algorithm SHA256).Hash -ne 'D6D27609300F3FC12EDFFE97BC02EDDBB5023550645519D705B2CD4DB1E86615'){throw 'Archive producer changed'}
$pointer="$data\Seals\$GateId\pointer.archive.json"
$deadline=[DateTime]::UtcNow.AddHours(4)
while(!(Test-Path -LiteralPath $pointer)){
    if([DateTime]::UtcNow -gt $deadline){throw 'The declared native gate was not sealed; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-$AnalysisSuffix"
& $python -I -S -B $analysis --data-root $data --gate-pointer $pointer --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
  --recovery-analysis-pointer "$data\Seals\node-recovery-9a6b648b-01-analysis-01\pointer.archive.json" `
  --recovery-gate-pointer "$data\Seals\node-recovery-9a6b648b-01\pointer.archive.json" `
  --archive-adapter $seal --archive-adapter-sha256 d6d27609300f3fc12edffe97bc02eddbb5023550645519d705b2cd4db1e86615 `
  --conduction-helper "$control\Analyze-Server15Conduction-v2.py" `
  --conduction-helper-sha256 a5b2dbe46dbec245ef2c96923a769deca6d34e9d3dc243868b9567a233ab4bc8 `
  --event-helper "$control\Analyze-Server15Factory-regeneration-v2.py" `
  --event-helper-sha256 21afe6e3cfc1c65b1dfc890bdae70837d04f97f2753f9de795e464d0052c962e `
  --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
  --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
  --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Analysis readback failed'}
if($analysisExit){throw 'The failed analysis is preserved; no physical model was rerun'}
