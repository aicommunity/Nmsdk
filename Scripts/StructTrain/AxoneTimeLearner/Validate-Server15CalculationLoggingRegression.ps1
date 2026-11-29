[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$native="$control\Validate-Server15NativeStudy-v3.ps1"
$seal="$control\Seal-Server15Attempt-logging-v1.py"
if((Get-FileHash $native).Hash -ne 'BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'){throw 'Native controller changed'}
& $native -RootCommit $RootCommit -StudyId 'calculation-logging' -ProtocolFile 'P2-native-probe-cost-v5.json' `
    -SmokeCase 'AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedPilot.cpp.obj') `
    -WallSeconds 1800 -PrerequisiteAnalysisId 'corrected-engineering-53818105-02' `
    -PrerequisiteNativeGateId 'native-probe-cost-full-53818105-01' `
    -RootBranch 'work/axone_timelearner/07-threshold-calibration' -ModuleWorkBranch 'work/axone_timelearner/07-threshold-calibration' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
if(!$?){throw 'Clean logging regression failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$id="calculation-logging-full-$short-01";$output="$data\Experiments\$id-cost-analysis-01"
$sealSha=(Get-FileHash $seal).Hash.ToLowerInvariant()
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py" `
    --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
    --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --reference-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $sealSha --output $output --logging-regression
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Independent logging audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id "$id-cost-analysis-01"
if($LASTEXITCODE){throw 'Logging audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id-cost-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Logging audit readback failed'}
if($analysisExit){throw 'Independent logging audit failed; native data preserved'}
