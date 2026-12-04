[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$branch='work/axone_timelearner/176-main-training-lineage-repair';$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$setup="$data\Setup\prepare-$short-01"
$buildEvidence="$data\Builds\build-$short-01";$nativeId="training-lineage-$short-01"
$native="$data\NativeChecks\$nativeId";$out="$control\training-lineage-acceptance-$short-01"
$initializer="$control\p4-frozen-reader-queue-source-01\source\Scripts\StructTrain\AxoneTimeLearner\Initialize-Server15-reference-v4.ps1"
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if((Get-FileHash -LiteralPath $initializer).Hash.ToLowerInvariant() -ne '5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'){throw 'Initializer changed'}
foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence,$native,$out)){
    if(Test-Path -LiteralPath $path){throw "Fresh acceptance namespace required: $path"}
}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_training_lineage_sdk_acceptance';schema_version=1;root_commit=$RootCommit;
    started_utc=[DateTime]::UtcNow.ToString('o');process_id=$PID;producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    finished=$false;complete=$false;full_sdk_compiled=$false;engineering_native_started=$false;
    primary_M4_training_started=$false;classification_evaluated=$false;phase='preflight';error=$null}
function Save-State { [IO.File]::WriteAllText("$out\state.json",($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false)) }
function Set-Phase([string]$phase){$state.phase=$phase;Save-State;Write-Output $phase}
Save-State
try {
    $prior=Get-Content -LiteralPath "$data\Experiments\main-native-3aa9e3c8-c00-01\group-run.json" -Raw|ConvertFrom-Json
    if(!$prior.all_owned_worker_jobs_closed -or $prior.all_workers_completed){throw 'Expected closed negative original group'}
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
    Set-Phase 'initializing_fresh_sdk'
    & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
        -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\41f4f1c4'
    if($LASTEXITCODE){throw 'Engineering SDK initialization failed'}
    Set-Phase 'building_fresh_sdk'
    & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
        -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
        -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
        -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
        -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
        -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
            'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
            'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj')
    if($LASTEXITCODE){throw 'Engineering SDK build failed'}
    $state.full_sdk_compiled=$true
    Set-Phase 'running_two_engineering_archive_cases'
    $state.engineering_native_started=$true;Save-State
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
        --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-archive-lineage-journal-admission-v1.json" `
        --data-root $data --output $native --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
        --expected-root-commit $RootCommit --partition all --wall-seconds 900 --memory-bytes 1073741824
    $nativeExit=$LASTEXITCODE
    if(Test-Path -LiteralPath "$native\result.json"){
        & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Seal-Server15Attempt.py" `
            --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $native `
            --role native --seal-id $nativeId --maximum-bytes 4294967296 --maximum-files 20000
        if($LASTEXITCODE){throw 'Engineering Native seal failed'}
        & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Seal-Server15Attempt.py" `
            --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
            --verify-pointer "$data\Seals\$nativeId\pointer.archive.json" --maximum-bytes 4294967296 --maximum-files 20000
        if($LASTEXITCODE){throw 'Engineering Native archive verification failed'}
    }
    if($nativeExit){throw 'Engineering archive cases failed; no automatic retry'}
    $state.complete=$true;Set-Phase 'engineering_cases_closed_primary_recovery_pending'
} catch {$state.error=$_.Exception.Message;Save-State;throw}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
