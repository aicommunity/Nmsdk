[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-local-evaluation-v1.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Local evaluation archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous="$control\all-span-local-continuation-01";$deadline=[DateTime]::UtcNow.AddDays(7)
while($true){
    $state=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $launch=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($state.kind -ne 'axone_all_spans_local_continuation_sequence' -or $state.process_id -ne $launch.process_id -or
       $launch.plan_sha256 -ne 'd4bb99ce05a690ad366e9d055786cfd4ca86861ae2464e62054a1c8ae8de9608' -or
       (Get-FileHash -LiteralPath "$previous\plan.json").Hash.ToLowerInvariant() -ne $launch.plan_sha256 -or
       [string]::Join(',',$state.remaining_spans_ms) -ne '50,100,200,480' -or
       $state.completed_25_ms_reexecuted -ne $false -or $state.new_dendritic_training -ne $false){throw 'P5 continuation identity changed'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($state.process_id)";$alive=$false
    if($process -and $process.CommandLine -match ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){
        $body=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]));$alive=($body -ceq $launch.wrapper)
    }
    if($state.finished -eq $true -and !$alive){
        if($state.complete -ne $true){throw 'P5 did not complete; no evaluation SDK, build or model started'}
        break
    }
    if(!$alive){throw 'P5 owner handle missing without terminal state; preserve and inspect its jobs'}
    if([DateTime]::UtcNow -gt $deadline){throw 'P5 is still live; evaluation has not started'}
    Start-Sleep -Seconds 5
}
$summaryId='p5-all-spans-training-0a8795fa-01-summary-01'
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$summaryId\pointer.archive.json"
if($LASTEXITCODE){throw 'P5 aggregate archive did not verify'}
$pointer=Get-Content -LiteralPath "$data\Seals\$summaryId\pointer.archive.json" -Raw|ConvertFrom-Json
$summary=Get-Content -LiteralPath "$data\Experiments\$summaryId\result.json" -Raw|ConvertFrom-Json
if($pointer.status.role -ne 'analysis' -or $pointer.status.analysis_complete -ne $true -or
   $summary.kind -ne 'axone_all_spans_local_m4_training_summary' -or $summary.analysis_complete -ne $true -or
   $summary.scientific_conditions -ne 50 -or $summary.native_cases -ne 55 -or $summary.cold_cases -ne 50 -or
   $summary.builder_checks -ne 5 -or $summary.conditions.Count -ne 50 -or $summary.parents.Count -ne 5 -or
   $summary.calibration_and_test_executed -ne $false){throw 'Complete five-duration P5 aggregate required'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon build or native process is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh evaluation SDK/build namespaces required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before building'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch 'work/axone_timelearner/51-p5-reader-lineage' -ModuleWorkBranch 'work/axone_timelearner/51-p5-reader-lineage'
        if($LASTEXITCODE){throw 'Evaluation SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj')
        if($LASTEXITCODE){throw 'Evaluation C++ build failed'}
    } finally {
        foreach($x in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
            @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($x.path)\$($x.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $x.path --role $x.role --seal-id $x.id
                if($LASTEXITCODE){throw 'Evaluation setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($x.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Evaluation setup/build readback failed'}
            }
        }
    }
    $id="p6-local-evaluation-admission-full-$short-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
        --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-all-spans-local-m4-evaluation-admission-v2.json" `
        --data-root $data --output "$data\NativeChecks\$id" --archive-id $archive --expected-root-commit $RootCommit `
        --partition all --wall-seconds 600 --memory-bytes 4294967296
    $nativeExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$data\NativeChecks\$id\result.json")){throw 'Evaluation admission terminal record missing'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$id" --role native --seal-id $id
    if($LASTEXITCODE){throw 'Evaluation admission sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE -or $nativeExit){throw 'Evaluation declaration admission failed; no scientific P6 started'}
} finally {if($lock){$lock.Dispose()}}
