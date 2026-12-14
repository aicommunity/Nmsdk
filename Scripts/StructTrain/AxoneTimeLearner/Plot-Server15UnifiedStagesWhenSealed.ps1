[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$short=$RootCommit.Substring(0,8)
$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
$deps=Get-Content "$control\unified-figure-dependencies-v1.json" -Raw | ConvertFrom-Json
if($deps.kind -ne 'axone_unified_figure_dependencies' -or $deps.schema_version -ne 1 -or $deps.native_source_commit -ne $RootCommit){throw 'Matching figure declaration required'}
if((Get-FileHash "$control\unified-validation-dependencies-v1.json").Hash.ToLowerInvariant() -ne $deps.native_dependencies_sha256){throw 'Native analysis dependency declaration changed'}
$roles=@{}
foreach($entry in $deps.entries){
    $file=Join-Path $control $entry.stage_file
    if((Get-FileHash $file).Hash.ToLowerInvariant() -ne $entry.sha256){throw "Changed figure dependency: $($entry.role)"}
    $roles[$entry.role]=@{path=$file;sha=$entry.sha256}
}
$seal=$roles['seal'].path;$sealSha=$roles['seal'].sha
function Wait-ClosedAnalysis([string]$Id,[string]$GateId){
    $deadline=[DateTime]::UtcNow.AddHours(12);$pointer="$data\Seals\$Id\pointer.archive.json"
    while(!(Test-Path -LiteralPath $pointer)){
        foreach($study in @('network-archive','qt-json-immutability','local-training','native-probe-cost')){
            foreach($scope in @('smoke','full')){
                $path="$data\Seals\$study-$scope-$short-01\pointer.archive.json"
                if((Test-Path -LiteralPath $path) -and (Get-Content $path -Raw | ConvertFrom-Json).status.native_checks_passed -ne $true){throw "Prior native stage failed: $study-$scope"}
            }
        }
        foreach($setupId in @("prepare-$short-01","build-$short-01")){
            $path="$data\Seals\$setupId\pointer.archive.json"
            if((Test-Path -LiteralPath $path) -and (Get-Content $path -Raw | ConvertFrom-Json).status.entrypoint_completed -ne $true){throw "Prior setup/build failed: $setupId"}
        }
        $gatePointer="$data\Seals\$GateId\pointer.archive.json"
        if((Test-Path -LiteralPath $gatePointer) -and (Get-Content $gatePointer -Raw | ConvertFrom-Json).status.native_checks_passed -ne $true){throw 'Requested native group failed'}
        $summary="$data\Seals\unified-validation-$short-01\pointer.archive.json"
        if((Test-Path -LiteralPath $summary) -and (Get-Content $summary -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Unified native/analysis chain closed unsuccessfully'}
        if([DateTime]::UtcNow -gt $deadline){throw 'Closed analysis deadline exceeded'}
        Start-Sleep -Seconds 5
    }
    if((Get-Content $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Requested independent analysis failed'}
    $native=Get-Content "$data\NativeChecks\$GateId\result.json" -Raw | ConvertFrom-Json
    if($native.source_commit -ne $RootCommit -or $native.native_checks_passed -ne $true){throw 'Figure source commit mismatch'}
}
# Do not place Matplotlib work alongside the paired wall-clock cost measurement.
Wait-ClosedAnalysis "native-probe-cost-full-$short-01-cost-analysis-01" "native-probe-cost-full-$short-01"
& $python -I -B -c "import matplotlib; assert matplotlib.__version__=='3.10.7'; print('Renderer 3.10.7 available; no model executed')"
if($LASTEXITCODE){throw 'Figure renderer unavailable'}
foreach($entry in @(@{role='local';study='local-training'},@{role='cost';study='native-probe-cost'},@{role='calibration';study='threshold-calibration'})){
    $role=$entry.role;$gate="$($entry.study)-full-$short-01";$analysis="$gate-$role-analysis-01"
    Wait-ClosedAnalysis $analysis $gate
    $id="$gate-figures-01";$output="$data\Experiments\$id"
    $producer=$roles[$role].path;$expectedAnalysisSha=$deps.analysis_producer_sha256.$role
    & $python -I -B $producer --data-root $data --archive-id $archive --analysis-pointer "$data\Seals\$analysis\pointer.archive.json" `
        --gate-pointer "$data\Seals\$gate\pointer.archive.json" --archive-adapter $seal --archive-adapter-sha256 $sealSha `
        --analysis-producer-sha256 $expectedAnalysisSha --output $output
    $plotExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Figure producer did not leave a terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    Copy-Item -LiteralPath "$control\unified-figure-dependencies-v1.json" -Destination "$output\figure-dependencies.json"
    Copy-Item -LiteralPath "$control\unified-validation-dependencies-v1.json" -Destination "$output\native-dependencies.json"
    @{root_commit=$RootCommit;analysis_id=$analysis;gate_id=$gate;renderer_python=$python;role=$role;
      producer_sha256=(Get-FileHash $producer).Hash;controller_sha256=(Get-FileHash $PSCommandPath).Hash} |
      ConvertTo-Json | Set-Content "$output\controller-invocation.json" -Encoding UTF8
    & $stdlib -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
    if($LASTEXITCODE){throw 'Figure seal failed'}
    & $stdlib -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Figure readback failed'}
    if($plotExit){throw 'Figure failure preserved; no model rerun'}
}
