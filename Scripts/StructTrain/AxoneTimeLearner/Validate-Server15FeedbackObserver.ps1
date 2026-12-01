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
$runtime="$data\Runtime\$short-release-01";$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01"
$seal="$control\Seal-Server15Attempt-all-spans-v1.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous=Get-Content -LiteralPath "$control\cold-feedback-sequence-03\state.json" -Raw|ConvertFrom-Json
$stop=Get-Content -LiteralPath "$control\local-m4-baseline-stop-01\result.json" -Raw|ConvertFrom-Json
if($previous.finished -ne $true -or $previous.complete -ne $false -or
   $previous.error -ne 'Native failure preserved: local-m4-full-076e0260-01' -or
   $stop.complete -ne $true -or $stop.job_terminated -ne $true -or $stop.full_p5_group_accepted -ne $false){
    throw 'Preserved legacy pilot closure required'
}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\local-m4-full-076e0260-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Legacy closure readback failed'}
$lock=$null
try {
    $lock=[IO.File]::Open("$control\cold-feedback-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'An axon build or native process is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh SDK/build namespaces required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before building'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch 'work/axone_timelearner/39-local-feedback-observer' -ModuleWorkBranch 'work/axone_timelearner/39-local-feedback-observer'
        if($LASTEXITCODE){throw 'Feedback observer SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj')
        if($LASTEXITCODE){throw 'Feedback observer build failed'}
    } finally {
        foreach($x in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
            @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($x.path)\$($x.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $x.path --role $x.role --seal-id $x.id
                if($LASTEXITCODE){throw 'Setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($x.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Setup/build readback failed'}
            }
        }
    }
    function Invoke-Gate([string]$Id,[string]$Protocol,[int]$Wall) {
        & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
            --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
            --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$Protocol.json" `
            --data-root $data --output "$data\NativeChecks\$Id" --archive-id $archive `
            --expected-root-commit $RootCommit --partition all --wall-seconds $Wall --memory-bytes 4294967296
        $nativeExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$data\NativeChecks\$Id\result.json")){throw 'Native terminal record missing'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$Id" --role native --seal-id $Id
        if($LASTEXITCODE){throw 'Native sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE -or $nativeExit){throw "Native failure preserved: $Id"}
    }
    function Close-Analysis([string]$Id,[int]$AnalysisExit){
        $output="$data\Experiments\$Id"
        if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Independent analysis terminal record missing'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $Id
        if($LASTEXITCODE){throw 'Independent analysis sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE -or $AnalysisExit){throw 'Independent analysis failed; original data preserved'}
    }
    $helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
    $id="local-feedback-observer-full-$short-01";Invoke-Gate $id 'P5-local-feedback-observer-v1' 7200
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalTraining.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
        --auditor "$sdk\Scripts\StructTrain\TimeLearner\native_evidence.py" `
        --auditor-sha256 (Get-FileHash -LiteralPath "$sdk\Scripts\StructTrain\TimeLearner\native_evidence.py").Hash.ToLowerInvariant() `
        --output "$data\Experiments\$id-analysis-01"
    Close-Analysis "$id-analysis-01" $LASTEXITCODE
    $id="cold-feedback-full-$short-01";Invoke-Gate $id 'P5-local-m4-initialization-v4' 600
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15ColdFeedback.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
        --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output "$data\Experiments\$id-analysis-01"
    Close-Analysis "$id-analysis-01" $LASTEXITCODE
    Invoke-Gate "main-axone-admission-full-$short-01" 'P4-main-axone-admission-v5' 600
    Invoke-Gate "main-evaluation-admission-full-$short-01" 'P6-main-axone-evaluation-admission-v8' 600
    $id="local-m4-observer-control-full-$short-01";Invoke-Gate $id 'P5-local-m4-observer-control-v1' 3600
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalFeedbackM4Control.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
        --baseline-pointer "$data\Seals\local-m4-smoke-076e0260-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --output "$data\Experiments\$id-analysis-01"
    Close-Analysis "$id-analysis-01" $LASTEXITCODE
} finally {if($lock){$lock.Dispose()}}
