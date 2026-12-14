[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$SealSha256=$SealSha256.ToLowerInvariant()
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$native="$control\Validate-Server15NativeStudy-v3.ps1";$seal="$control\Seal-Server15Attempt-common-conditions-v2.py"
if((Get-FileHash $native).Hash -ne 'BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'){throw 'Native controller changed'}
if((Get-FileHash $seal).Hash -ne $SealSha256){throw 'Declared common conditions archive adapter changed'}
& $native -RootCommit $RootCommit -StudyId 'common-conditions' -ProtocolFile 'P3-P6-common-conditions-v2.json' `
    -SmokeCase 'P4P6Input/AxoneCommonInputSource.ReadsEveryDeclaredFrontWithResetAndMonotonicClocks/span25_rewind' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCommonInputCorpus.cpp.obj',
                       'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneReceiverKernel.cpp.obj') `
    -WallSeconds 3600 -PrerequisiteAnalysisId 'calculation-logging-full-9ffd322e-01-cost-analysis-01' `
    -PrerequisiteNativeGateId 'calculation-logging-full-9ffd322e-01' `
    -RootBranch 'work/axone_timelearner/08-common-inputs' -ModuleWorkBranch 'work/axone_timelearner/08-common-inputs' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
if(!$?){throw 'Common conditions native verification failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short";$id="common-conditions-full-$short-01"
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
foreach($audit in @(@{script='Analyze-Server15CommonInputCorpus.py';suffix='input-analysis'},
                     @{script='Analyze-Server15ReceiverKernel.py';suffix='kernel-analysis'})){
    $analysisId="$id-$($audit.suffix)-01";$output="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\$($audit.script)" `
        --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path "$output\result.json")){throw 'Independent common conditions audit has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'Common conditions audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE){throw 'Common conditions audit readback failed'}
    if($analysisExit){throw 'Independent common conditions audit failed; model data preserved'}
}
