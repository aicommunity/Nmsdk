[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$native="$control\Validate-Server15NativeStudy-v3.ps1";$seal="$control\Seal-Server15Attempt-common-inputs-v1.py"
if((Get-FileHash $native).Hash -ne 'BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'){throw 'Native controller changed'}
if((Get-FileHash $seal).Hash -ne $SealSha256){throw 'Declared common-input archive adapter changed'}
& $native -RootCommit $RootCommit -StudyId 'common-inputs' -ProtocolFile 'P4-P6-common-inputs-v1.json' `
    -SmokeCase 'P4P6Input/AxoneCommonInputSource.ReadsEveryDeclaredFrontWithResetAndMonotonicClocks/span25_rewind' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCommonInputCorpus.cpp.obj') `
    -WallSeconds 3600 -PrerequisiteAnalysisId 'calculation-logging-full-9ffd322e-01-cost-analysis-01' `
    -PrerequisiteNativeGateId 'calculation-logging-full-9ffd322e-01' `
    -RootBranch 'work/axone_timelearner/08-common-inputs' -ModuleWorkBranch 'work/axone_timelearner/08-common-inputs' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
if(!$?){throw 'Common-input native source verification failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$id="common-inputs-full-$short-01";$output="$data\Experiments\$id-analysis-01"
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15CommonInputCorpus.py" `
    --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
    --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Independent common-input audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Common-input audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Common-input audit readback failed'}
if($analysisExit){throw 'Independent common-input audit failed; native source data preserved'}
