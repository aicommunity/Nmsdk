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
$seal="$control\Seal-Server15Attempt-foundation-v2.py"
if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Foundation adapter changed'}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'An axon native/build process is active; no integration build or model was started'}
foreach($id in @('calculation-logging-full-9ffd322e-01-cost-analysis-01','passive-transfer-full-9db86b41-01-analysis-01')){
    $pointer="$data\Seals\$id\pointer.archive.json"
    if(!(Test-Path -LiteralPath $pointer)){throw "Required audit has not closed: $id"}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Foundation prerequisite readback failed'}
    if((Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Foundation prerequisite audit failed'}
}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the 4 GiB native group'}
& $native -RootCommit $RootCommit -StudyId 'foundation' -ProtocolFile 'P2-P8-foundation-integration-v2.json' `
    -SmokeCase 'AxoneLocalPhysicalCheck.LocalAndTerminalControllersUseTheSameExclusiveLeaseRegistry' `
    -PreflightTargets @(
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_CompositeTraining.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_ModelIdentity.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneTimeLearner.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/__/__/__/Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_PassiveDendriticTransfer.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_RecognitionSomaLayout.cpp.obj') `
    -WallSeconds 28800 -MemoryBytes 4294967296 -PrerequisiteAnalysisId 'passive-transfer-full-9db86b41-01-analysis-01' `
    -RootBranch 'work/axone_timelearner/18-foundation-integration' -ModuleWorkBranch 'work/axone_timelearner/18-foundation-integration' `
    -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
if(!$?){throw 'Foundation native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$id="foundation-full-$short-01";$gatePointer="$data\Seals\$id\pointer.archive.json"
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
$helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant()
$sourceOutput="$data\Experiments\$id-source-analysis-01";$passiveOutput="$data\Experiments\$id-passive-analysis-01"
function Close-Analysis([string]$Output,[string]$Id,[int]$ExitCode){
    if(!(Test-Path -LiteralPath "$Output\result.json")){throw 'Independent foundation audit has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$Output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $Output --role analysis --seal-id $Id
    if($LASTEXITCODE){throw 'Foundation audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Foundation audit readback failed'}
    if($ExitCode){throw "Independent foundation audit failed: $Id; preserve native data"}
}
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15SourceBindingIntegration.py" `
    --combined-foundation --data-root $data --archive-id $archive --gate-pointer $gatePointer `
    --pilot-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
    --dendritic-pointer "$data\Seals\passive-transfer-full-9db86b41-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper --gate-helper-sha256 $helperSha --output $sourceOutput
Close-Analysis $sourceOutput "$id-source-analysis-01" $LASTEXITCODE
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15PassiveTransfer.py" `
    --combined-foundation --data-root $data --archive-id $archive --gate-pointer $gatePointer `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper --gate-helper-sha256 $helperSha --output $passiveOutput
Close-Analysis $passiveOutput "$id-passive-analysis-01" $LASTEXITCODE
$output="$data\Experiments\$id-integration-analysis-01"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15FoundationIntegration.py" `
    --data-root $data --archive-id $archive --gate-pointer $gatePointer `
    --source-analysis-pointer "$data\Seals\$id-source-analysis-01\pointer.archive.json" `
    --passive-analysis-pointer "$data\Seals\$id-passive-analysis-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper --gate-helper-sha256 $helperSha --output $output
Close-Analysis $output "$id-integration-analysis-01" $LASTEXITCODE
