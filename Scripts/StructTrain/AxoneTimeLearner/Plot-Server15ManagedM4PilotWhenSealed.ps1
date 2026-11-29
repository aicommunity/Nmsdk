[CmdletBinding()]
param([ValidatePattern('^managed-m4-pilot-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='managed-m4-pilot-full-ec479435-01',
      [ValidatePattern('^figures-[0-9]+$')][string]$FigureSuffix='figures-02')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Plot-Server15ManagedM4Pilot-v2.py";$seal="$control\Seal-Server15Attempt-m4-figures-v20.py"
if((Get-FileHash -LiteralPath $producer).Hash -ne 'CA6BBA3A89418AA5F7929DBE43401A6C0E40F241B92EF788655D984752FFEC84'){throw 'M4 plotter changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne 'FD3D3B6B0802AF395EDA69F564D068404CD319EECE956D38ECA603313F11F64D'){throw 'M4 figures archive adapter changed'}
& $python -I -B -c 'import matplotlib,sys;matplotlib.use(sys.argv[1]);print(matplotlib.__version__,matplotlib.get_backend())' Agg
if($LASTEXITCODE){throw 'M4 renderer preflight failed'}
$analysis="$data\Seals\$GateId-analysis-01\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(8)
$short=($GateId -split '-')[-2]
while(!(Test-Path -LiteralPath $analysis)){
    foreach($id in @($GateId,$GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
                ($status.role -in @('setup','build') -and $status.entrypoint_completed -ne $true)){
                throw "Prior attempt failed: $id. No M4 figures were produced."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'M4 audit did not close; no figures were produced'}
    Start-Sleep -Seconds 5
}
$id="$GateId-$FigureSuffix";$output="$data\Experiments\$id"
& $python -I -B $producer --data-root $data --archive-id $archive --analysis-pointer $analysis `
    --gate-pointer "$data\Seals\$GateId\pointer.archive.json" --archive-adapter $seal `
    --archive-adapter-sha256 fd3d3b6b0802af395eda69f564d068404cd319eece956d38eca603313f11f64d --output $output
$plotExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
if($LASTEXITCODE){throw 'M4 figures sealing failed'}
& $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'M4 figures readback failed'}
if($plotExit){throw 'Failed M4 figures attempt preserved; no model rerun'}
