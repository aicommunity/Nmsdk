[CmdletBinding()]
param([ValidatePattern('^recovery-confirmation-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='recovery-confirmation-full-40f8a44b-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
$plot="$control\Plot-Server15Conduction-v3.py";$seal="$control\Seal-Server15Attempt-native-probe-v13.py"
if((Get-FileHash -LiteralPath $plot).Hash -ne '9D17C97CA95D506E13F81AF63ED024FDBED762CC484B95DD7FE116B0EDCA6C3F'){throw 'Plot producer changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne 'C155BEBB606E9EC31E1C7A9924C77F449B354353610F94F2086AFA4737A75DAD'){throw 'Archive adapter changed'}
$pointer="$data\Seals\$GateId-analysis-01\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(4)
while(!(Test-Path -LiteralPath $pointer)){
    if([DateTime]::UtcNow -gt $deadline){throw 'Confirmation analysis has not closed; no figures produced'}
    Start-Sleep -Seconds 5
}
$id="$GateId-combined-figures-01"
& $python -I -B $plot --data-root $data --archive-id $archive --analysis-pointer $pointer `
  --supplementary-analysis-pointer "$data\Seals\recovery-alternative-full-18c3e23b-01-analysis-01\pointer.archive.json" `
  --archive-adapter $seal --archive-adapter-sha256 c155bebb606e9ec31e1c7a9924c77f449b354353610f94f2086afa4737a75dad `
  --output "$data\Experiments\$id"
$plotExit=$LASTEXITCODE
& $python -I -B $seal --data-root $data --archive-id $archive --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Figure sealing failed'}
& $python -I -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Figure readback failed'}
if($plotExit){throw 'Failed figure production preserved; no physical model repeated'}
