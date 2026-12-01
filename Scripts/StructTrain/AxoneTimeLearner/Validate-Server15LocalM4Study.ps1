[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-local-m4-foundation-v3.py"
if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Declared M4 archive adapter changed'}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'An axon native/build process is active; no local M4 build or model was started'}
foreach($prerequisite in @('canonical-pilot-full-379222ec-01-analysis-03','canonical-metadata-full-34e5817d-01-analysis-01',
    'uniform-node-profile-full-ec479435-01-analysis-01','foundation-full-6d672d96-01-integration-analysis-01')){
    $pointer="$data\Seals\$prerequisite\pointer.archive.json"
    if(!(Test-Path -LiteralPath $pointer)){throw 'A prerequisite has not closed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'M4 prerequisite readback failed'}
    if((Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'M4 prerequisite analysis failed'}
}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the 4 GiB native group'}
& $native -RootCommit $RootCommit -StudyId 'local-m4' -ProtocolFile 'P5-local-m4-training-v4.json' `
    -SmokeCase 'P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj') `
    -WallSeconds 21600 -MemoryBytes 4294967296 `
    -PrerequisiteAnalysisId 'foundation-full-6d672d96-01-integration-analysis-01' `
    -PrerequisiteNativeGateId 'canonical-pilot-full-379222ec-01' `
    -RootBranch 'work/axone_timelearner/19-local-m4-foundation' -ModuleWorkBranch 'work/axone_timelearner/19-local-m4-foundation' `
    -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
if(!$?){throw 'Local M4 native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short";$id="local-m4-full-$short-01"
$output="$data\Experiments\$id-analysis-01";$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalM4Study.py" `
    --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --canonical-pointer "$data\Seals\canonical-pilot-full-379222ec-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
    --gate-helper $helper --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Independent local M4 analysis has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Local M4 analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Local M4 analysis readback failed'}
if($analysisExit){throw 'Independent local M4 audit failed; all original model data preserved'}
