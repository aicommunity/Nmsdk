[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
      [ValidatePattern('^[a-z0-9-]+$')][string]$PrerequisiteNativeGateId='canonical-pilot-full-379222ec-01',
      [ValidatePattern('^[a-z0-9-]+$')][string]$PrerequisiteAnalysisId='canonical-pilot-full-379222ec-01-analysis-03')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$SealSha256=$SealSha256.ToLowerInvariant()
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-passive-transfer-v1.py"
if((Get-FileHash $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded native controller changed'}
if((Get-FileHash $seal).Hash -ne $SealSha256){throw 'Declared passive transfer archive adapter changed'}
foreach($prerequisite in @('common-conditions-full-89d084b1-01-kernel-analysis-01',$PrerequisiteAnalysisId)){
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$prerequisite\pointer.archive.json"
    if($LASTEXITCODE){throw 'Passive transfer prerequisite readback failed'}
    if((Get-Content "$data\Seals\$prerequisite\pointer.archive.json" -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Passive transfer prerequisite audit failed'}
}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve at least 8 GiB available before the bounded 4 GiB native job'}
& $native -RootCommit $RootCommit -StudyId 'passive-transfer' -ProtocolFile 'P3-passive-transfer-v5.json' `
    -SmokeCase 'P3Passive/PassiveDendriticTransfer.MeasuresActualDelayAndLossBeforeSelectingLengthBounds/length1_c25pf' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_PassiveDendriticTransfer.cpp.obj',
        'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_RecognitionSomaLayout.cpp.obj') `
    -WallSeconds 21600 -MemoryBytes 4294967296 -PrerequisiteAnalysisId $PrerequisiteAnalysisId -PrerequisiteNativeGateId $PrerequisiteNativeGateId `
    -RootBranch 'work/axone_timelearner/10-passive-transfer' -ModuleWorkBranch 'work/axone_timelearner/10-passive-transfer' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
if(!$?){throw 'Passive transfer native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short";$id="passive-transfer-full-$short-01"
$output="$data\Experiments\$id-analysis-01";$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
$git=Get-Command git -ErrorAction Stop;& $git.Source --version
if($LASTEXITCODE){throw 'Git source closure reader unavailable'}
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15PassiveTransfer.py" `
    --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
    --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Independent passive transfer audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Passive transfer audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Passive transfer audit readback failed'}
if($analysisExit){throw 'Independent passive transfer audit failed; actual model data preserved'}
