[CmdletBinding()]
param([ValidatePattern('^threshold-calibration-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='threshold-calibration-full-4df231cb-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Plot-Server15ThresholdCalibration-v1.py";$seal="$control\Seal-Server15Attempt-threshold-calibration-v25.py"
if((Get-FileHash -LiteralPath $producer).Hash -ne 'CDDDC3F6611B7E700E40DBAAB0A44E967D872DA094FFA9083E87B1641F6EDAEA'){throw 'Calibration plotter changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne '55269D60EF7C838D495009DD08BB0A71E9CEAF34B26F733C3C68FABC15561E33'){throw 'Calibration archive adapter changed'}
& $python -I -B -c 'import matplotlib,sys;matplotlib.use(sys.argv[1]);assert matplotlib.__version__==sys.argv[2];print(matplotlib.__version__,matplotlib.get_backend())' Agg 3.10.7
if($LASTEXITCODE){throw 'Calibration renderer preflight failed'}
$analysis="$data\Seals\$GateId-analysis-01\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(12)
$short=($GateId -split '-')[-2]
while(!(Test-Path -LiteralPath $analysis)){
    foreach($id in @($GateId,$GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01",'learned-readout-full-c0b02ce9-01',
        'local-training-full-b63e4554-01','network-archive-full-46061b52-01','uniform-node-profile-full-ec479435-01',
        'managed-m4-pilot-full-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
                ($status.role -in @('setup','build') -and $status.entrypoint_completed -ne $true)){
                throw "Prior attempt failed: $id. No calibration figures were produced."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Calibration audit did not close; no figures were produced'}
    Start-Sleep -Seconds 5
}
$id="$GateId-figures-01";$output="$data\Experiments\$id"
& $python -I -B $producer --data-root $data --archive-id $archive --analysis-pointer $analysis `
    --gate-pointer "$data\Seals\$GateId\pointer.archive.json" --archive-adapter $seal `
    --archive-adapter-sha256 '55269d60ef7c838d495009dd08bb0a71e9ceaf34b26f733c3c68fabc15561e33' --output $output
$plotExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Calibration figures sealing failed'}
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Calibration figures readback failed'}
if($plotExit){throw 'Failed calibration figures preserved; no model rerun'}
