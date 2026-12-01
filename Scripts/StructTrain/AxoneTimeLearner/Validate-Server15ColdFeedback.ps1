[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$bounded="$control\Validate-Server15BoundedStudy-v1.ps1"
$seal="$control\Seal-Server15Attempt-cold-feedback-v3.py"
if((Get-FileHash -LiteralPath $bounded).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Cold archive adapter changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$lock=$null
try {
    $lock=[IO.File]::Open("$control\cold-feedback-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'An axon build or native process is active'}
    & $bounded -RootCommit $RootCommit -StudyId 'cold-feedback' -ProtocolFile 'P5-local-m4-initialization-v3.json' `
        -SmokeCase 'P5LocalM4/AxoneLocalM4Study.ConstructsCompleteColdGraphWithoutCalculation/aligned_teacher_frozen' `
        -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj') `
        -WallSeconds 600 -MemoryBytes 4294967296 `
        -PrerequisiteAnalysisId 'foundation-full-6d672d96-01-integration-analysis-01' `
        -PrerequisiteNativeGateId 'canonical-pilot-full-379222ec-01' `
        -RootBranch 'work/axone_timelearner/37-all-span-local-runtime' `
        -ModuleWorkBranch 'work/axone_timelearner/37-all-span-local-runtime' `
        -InitializerFile 'Initialize-Server15-managed-v3.ps1' `
        -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
    if(!$?){throw 'Cold construction native gate failed'}
    $helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
    $analysisId="cold-feedback-full-$short-01-analysis-01";$output="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15ColdFeedback.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\cold-feedback-full-$short-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Cold independent analysis has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'Cold analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE -or $analysisExit){throw 'Cold independent audit failed; original observations preserved'}

    function Invoke-AxoneGate([string]$Id,[string]$Protocol,[int]$Wall,[string]$Case='') {
        $arguments=@('-I','-S','-B',"$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py",
            '--source-root',$sdk,'--runtime',$runtime,'--cache',"$build\CMakeCache.txt",'--protocol',
            "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$Protocol",
            '--data-root',$data,'--output',"$data\NativeChecks\$Id",'--archive-id',$archive,
            '--expected-root-commit',$RootCommit,'--partition','all','--wall-seconds',"$Wall",'--memory-bytes','4294967296')
        if($Case){$arguments+=@('--case-id',$Case)}
        & $python @arguments
        $nativeExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$data\NativeChecks\$Id\result.json")){throw 'Native attempt has no terminal record'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$Id" --role native --seal-id $Id
        if($LASTEXITCODE){throw 'Native sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE -or $nativeExit){throw "Native failure preserved: $Id"}
    }
    Invoke-AxoneGate "main-axone-admission-full-$short-01" 'P4-main-axone-admission-v4.json' 600
    Invoke-AxoneGate "main-evaluation-admission-full-$short-01" 'P6-main-axone-evaluation-admission-v7.json' 600
    Invoke-AxoneGate "local-m4-smoke-$short-01" 'P5-local-m4-training-v7.json' 21600 `
        'P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
    Invoke-AxoneGate "local-m4-full-$short-01" 'P5-local-m4-training-v7.json' 21600
    $id="local-m4-full-$short-01";$output="$data\Experiments\$id-analysis-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalM4Study.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --canonical-pointer "$data\Seals\canonical-pilot-full-379222ec-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$output\result.json")){throw 'P5 independent analysis has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id "$id-analysis-01"
    if($LASTEXITCODE){throw 'P5 independent analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
    if($LASTEXITCODE -or $analysisExit){throw 'P5 independent audit failed; original training data preserved'}
} finally {
    if($lock){$lock.Dispose()}
}
