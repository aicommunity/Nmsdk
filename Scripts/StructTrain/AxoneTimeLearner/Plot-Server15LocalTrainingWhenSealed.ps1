[CmdletBinding()]
param([ValidatePattern('^local-training-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='local-training-full-b63e4554-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Plot-Server15LocalTraining-v1.py";$seal="$control\Seal-Server15Attempt-local-figures-v24.py"
if((Get-FileHash -LiteralPath $producer).Hash -ne '074E07F1A33D364C011F3BBA8876B8E6091E04D9ECB0ACACEAED17FE2F916539'){throw 'Local plotter changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne '8DC3FBBAE8130A393E19557C6CB5F4A7CF82D2A4656275D327E0D8E4AB68EEDD'){throw 'Local figures archive adapter changed'}
& $python -I -B -c 'import matplotlib,sys;matplotlib.use(sys.argv[1]);assert matplotlib.__version__==sys.argv[2];print(matplotlib.__version__,matplotlib.get_backend())' Agg 3.10.7
if($LASTEXITCODE){throw 'Local renderer preflight failed'}
$analysis="$data\Seals\$GateId-analysis-02\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(12)
$short=($GateId -split '-')[-2]
while(!(Test-Path -LiteralPath $analysis)){
    foreach($id in @($GateId,$GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01",'network-archive-full-46061b52-01',
        'uniform-node-profile-full-ec479435-01','managed-m4-pilot-full-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
                ($status.role -in @('setup','build') -and $status.entrypoint_completed -ne $true)){
                throw "Prior attempt failed: $id. No local figures were produced."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Local audit did not close; no figures were produced'}
    Start-Sleep -Seconds 5
}
$id="$GateId-figures-01";$output="$data\Experiments\$id"
& $python -I -B $producer --data-root $data --archive-id $archive --analysis-pointer $analysis `
    --gate-pointer "$data\Seals\$GateId\pointer.archive.json" --archive-adapter $seal `
    --archive-adapter-sha256 '8dc3fbbae8130a393e19557c6cb5f4a7cf82d2a4656275d327e0d8e4ab68eedd' --output $output
$plotExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Local figures sealing failed'}
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Local figures readback failed'}
if($plotExit){throw 'Failed local figures attempt preserved; no model rerun'}
