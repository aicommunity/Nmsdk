[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$native="$control\Validate-Server15BoundedStudy-v1.ps1"
$seal="$control\Seal-Server15Attempt-source-binding-v1.py"
if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Declared source-guard adapter changed'}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'An axon native/build process is active; no source-guard build or model was started'}
foreach($prerequisite in @('passive-transfer-full-9db86b41-01-analysis-01','calculation-logging-full-9ffd322e-01-cost-analysis-01')){
    $pointer="$data\Seals\$prerequisite\pointer.archive.json"
    if(!(Test-Path -LiteralPath $pointer)){throw 'Required baseline analysis has not closed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Source-guard baseline readback failed'}
    if((Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Baseline audit failed'}
}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the 4 GiB native group'}
& $native -RootCommit $RootCommit -StudyId 'source-binding' -ProtocolFile 'P2-P8-source-binding-integration-v7.json' `
    -SmokeCase 'AxoneLocalPhysicalCheck.LocalAndTerminalControllersUseTheSameExclusiveLeaseRegistry' `
    -PreflightTargets @(
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_CompositeTraining.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_ModelIdentity.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneTimeLearner.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/__/__/__/Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj') `
    -WallSeconds 7200 -MemoryBytes 4294967296 `
    -PrerequisiteAnalysisId 'canonical-metadata-full-34e5817d-01-analysis-01' `
    -PrerequisiteNativeGateId 'calculation-logging-full-9ffd322e-01' `
    -RootBranch 'work/axone_timelearner/16-source-binding-integration' -ModuleWorkBranch 'work/axone_timelearner/16-source-binding-integration' `
    -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
if(!$?){throw 'Source-guard native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$id="source-binding-full-$short-01";$output="$data\Experiments\$id-analysis-01"
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15SourceBindingIntegration.py" `
    --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --pilot-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
    --dendritic-pointer "$data\Seals\passive-transfer-full-9db86b41-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
    --gate-helper $helper --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Independent source-guard audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Source-guard audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Source-guard audit readback failed'}
if($analysisExit){throw 'Independent source-guard audit failed; all original model data preserved'}
