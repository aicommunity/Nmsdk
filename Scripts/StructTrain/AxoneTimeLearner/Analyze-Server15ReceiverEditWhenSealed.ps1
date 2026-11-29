[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^receiver-edit-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId,
      [ValidatePattern('^analysis-[0-9]+$')][string]$AnalysisSuffix='analysis-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$analysis="$control\Analyze-Server15ReceiverEdit-v1.py";$seal="$control\Seal-Server15Attempt-receiver-edit-v11.py"
if((Get-FileHash -LiteralPath $analysis).Hash -ne '48CB3649D235B4A0E9F22149729CF68E8F455FEB2AE4B5FCC70DB7679E59B18F'){throw 'Analysis producer changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne 'DB54C77F5FAD55B83277E940258290ADA6E2B07C8DAE0117AA03A5F93A6EC5AD'){throw 'Archive adapter changed'}
$pointer="$data\Seals\$GateId\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(4)
while(!(Test-Path -LiteralPath $pointer)){
    if([DateTime]::UtcNow -gt $deadline){throw 'Native edit evidence has not closed; no analysis started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$id="$GateId-$AnalysisSuffix"
& $python -I -S -B $analysis --data-root $data --archive-id $archive --gate-pointer $pointer `
  --archive-adapter $seal --archive-adapter-sha256 db54c77f5fad55b83277e940258290ada6e2b07c8dae0117aa03a5f93a6ec5ad `
  --conduction-helper "$control\Analyze-Server15Conduction-v2.py" --conduction-helper-sha256 a5b2dbe46dbec245ef2c96923a769deca6d34e9d3dc243868b9567a233ab4bc8 `
  --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Receiver edit analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Receiver edit analysis readback failed'}
if($analysisExit){throw 'The failed independent analysis is preserved; no physical model rerun'}
