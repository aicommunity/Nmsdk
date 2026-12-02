[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][string]$PreparationPath,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$InitializerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$OperationsCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$CapsuleSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$CapsulePolicySha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ConfigurationSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\lineage-evaluation-memory-v5-control-01";$short=$RootCommit.Substring(0,8)
$branch='work/axone_timelearner/108-p6-memory-evaluation'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$initializer=Join-Path $PSScriptRoot 'Initialize-Server15-reference-v4.ps1'
$seal=Join-Path $PSScriptRoot 'Seal-Server15Attempt.py'
$configuration=Join-Path $PSScriptRoot 'P6-memory-v5-controls-v1.json'
$capsuleHelper=Join-Path $PSScriptRoot 'runtime_execution_capsule.py'
$policy=Join-Path $PSScriptRoot 'runtime-capsule-v1.json'
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$executionRuntime="$data\Runtime\$short-execution-01"
$setup="$data\Setup\prepare-$short-memory-01";$buildEvidence="$data\Builds\build-$short-01"
$capsule="$data\Experiments\runtime-capsule-$short-01\capsule.json"
$state=@{kind='axone_lineage_evaluation_recovery_controls';schema_version=2;root_commit=$RootCommit;operations_commit=$OperationsCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');finished=$false;complete=$false;
    build_complete=$false;declaration_admission_complete=$false;actual_ten_worker_control_complete=$false;
    scientific_evaluation_started=$false;new_training=$false}
function Save-State {
    $state|ConvertTo-Json -Depth 10|Set-Content -LiteralPath "$output\state.tmp.json" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp.json" -Destination "$output\state.json" -Force
}
function Phase([string]$Name){$state.phase=$Name;Save-State}
function Seal-Terminal([string]$Path,[string]$Role,[string]$Id,[string]$Terminal){
    if(Test-Path -LiteralPath "$Path\$Terminal"){
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $Path --role $Role --seal-id $Id
        if($LASTEXITCODE){throw "Sealing failed: $Id"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE){throw "Archive readback failed: $Id"}
    }
}
$lock=$null;Save-State
try {
    $preparation=Get-Content -LiteralPath $PreparationPath -Raw|ConvertFrom-Json
    if($preparation.analysis_complete -ne $true -or $preparation.models_executed -ne $false -or
       @($preparation.generated_files).Count -ne 53 -or @($preparation.control_files).Count -ne 2){throw 'Qualified v5 sources required'}
    if((Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $SealSha256){throw 'Archive producer changed'}
    if((Get-FileHash -LiteralPath $initializer).Hash.ToLowerInvariant() -ne $InitializerSha256){throw 'Initializer changed'}
    foreach($item in @(@{path=$capsuleHelper;sha=$CapsuleSha256},@{path=$policy;sha=$CapsulePolicySha256},@{path=$configuration;sha=$ConfigurationSha256})){
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha){throw 'Qualified control input changed'}
    }
    $profile=Get-Content -LiteralPath $configuration -Raw|ConvertFrom-Json
    if($profile.kind -ne 'axone_P6_v5_controls_protocol' -or $profile.schema_version -ne 1 -or
       $profile.model_root_commit -ne $RootCommit -or $profile.control_namespace -ne 'lineage-evaluation-memory-v5-control-01' -or
       $profile.compile_jobs -ne 6 -or $profile.minimum_start_available_memory_bytes -ne 12884901888 -or
       $profile.reference_source_root -ne 'C:\Projects\nmsdk-axone-sdks\e61b9117' -or $profile.initializer_version -ne 4 -or
       $profile.source_preparation -ne $PreparationPath -or $profile.preparation_root_commit -ne $preparation.root_commit -or
       $profile.declaration_cpp_cases -ne 5 -or $profile.serial_native_cases -ne 1 -or $profile.parallel_native_cases -ne 10 -or
       $profile.control_windows -ne 99 -or $profile.group_coordinator_memory_bytes -ne 536870912 -or
       $profile.new_training -ne $false -or $profile.scientific_matrix_execution_allowed -ne $false){throw 'Control protocol differs'}
    $memoryPredecessor=Get-Content -LiteralPath "$control\lineage-evaluation-v4-matrix-control-01\state.json" -Raw|ConvertFrom-Json
    $memoryGroup=Get-Content -LiteralPath "$data\Experiments\local-p6-native-e61b9117-span25-01\group-run.json" -Raw|ConvertFrom-Json
    if($memoryPredecessor.finished -ne $true -or $memoryPredecessor.complete -ne $false -or
       $memoryPredecessor.root_commit -ne 'e61b9117958195a44f1b07d0f298c6d9ad79cb84' -or
       $memoryGroup.stop_reason -ne 'coordinator_private_commit_threshold' -or
       $memoryGroup.all_owned_worker_jobs_closed -ne $true){throw 'Retain the closed memory predecessor'}
    $previousControl=Get-Content -LiteralPath "$control\lineage-evaluation-memory-control-01\state.json" -Raw|ConvertFrom-Json
    if($previousControl.finished -ne $true -or $previousControl.complete -ne $true -or
       $previousControl.actual_ten_worker_control_complete -ne $true -or
       $previousControl.root_commit -ne 'b9f7e9852d3a61ff50c700007a6556743ae81235'){
        throw 'Retain the accepted previous memory control'
    }
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\native-group-control-b9f7e985-analysis-01\pointer.archive.json"
    if($LASTEXITCODE){throw 'Previous independent control changed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\p6-prefix-e61b9117-preserve-01\pointer.archive.json"
    if($LASTEXITCODE){throw 'Interrupted primary archive changed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\p6-memory-v5-source-01\pointer.archive.json"
    if($LASTEXITCODE){throw 'Current source preparation archive changed'}
    $failed=Get-Content -LiteralPath "$control\lineage-evaluation-v4-control-01\state.json" -Raw|ConvertFrom-Json
    if($failed.finished -ne $true -or $failed.complete -ne $false -or $failed.build_complete -ne $false -or
       $failed.error -ne 'pin-Libraries/Rdk-CvBasicLib failed: 128'){throw 'Retain the closed initialization failure'}
    $failedReference=Get-Content -LiteralPath "$control\lineage-evaluation-v4-control-02\state.json" -Raw|ConvertFrom-Json
    if($failedReference.finished -ne $true -or $failedReference.complete -ne $false -or
       $failedReference.build_complete -ne $false -or $failedReference.error -ne 'clone-Bin failed: 128'){
        throw 'Retain the closed reference-clone network failure'
    }
    $bootstrapFailure=Get-Content -LiteralPath "$control\lineage-evaluation-v4-control-03\state.json" -Raw|ConvertFrom-Json
    if($bootstrapFailure.finished -ne $true -or $bootstrapFailure.complete -ne $false -or
       $bootstrapFailure.build_complete -ne $false -or $bootstrapFailure.error -ne 'bootstrap-vcpkg failed: 1'){
        throw 'Retain the closed bootstrap download failure'
    }
    $refsFailure=Get-Content -LiteralPath "$control\lineage-evaluation-v4-control-04\state.json" -Raw|ConvertFrom-Json
    if($refsFailure.finished -ne $true -or $refsFailure.complete -ne $false -or
       $refsFailure.build_complete -ne $false -or $refsFailure.error -ne 'synchronize-cached-remote-refs failed: 128'){
        throw 'Retain the closed PowerShell ref input failure'
    }
    $old=Get-Content -LiteralPath "$control\json-evaluation-v3-matrix-control-01\state.json" -Raw|ConvertFrom-Json
    if($old.finished -ne $true -or $old.complete -ne $false){throw 'Retain the closed negative P6 predecessor'}
    $engineering=Get-Content -LiteralPath "$control\archive-lineage-runtime-02\state.json" -Raw|ConvertFrom-Json
    if($engineering.finished -ne $true -or $engineering.complete -ne $true -or
       $engineering.engineering_checks_complete -ne $true -or $engineering.root_commit -ne '07ae891f75b75acfed82285aaeb0c0268b13fe99'){
        throw 'Actual lineage and journal engineering checks must have completed'
    }
    $engineeringId='archive-lineage-journal-full-07ae891f-01'
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$engineeringId\pointer.archive.json"
    if($LASTEXITCODE){throw 'Engineering archive changed'}
    $checked=Get-Content -LiteralPath "$data\NativeChecks\$engineeringId\result.json" -Raw|ConvertFrom-Json
    if($checked.complete -ne $true -or $checked.native_checks_passed -ne $true -or $checked.expected_cases -ne 2){throw 'Two actual engineering checks required'}
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon model or build is active'}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 12GB){throw 'Reserve 12 GiB before building'}
    foreach($path in @($sdk,$build,$runtime,$executionRuntime,$setup,$buildEvidence,$capsule)){
        if(Test-Path -LiteralPath $path){throw 'Fresh SDK and control namespaces required'}
    }
    try {
        Phase 'initializing_sdk'
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\e61b9117'
        if($LASTEXITCODE){throw 'Recovery SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        # Reuse the two engineering checks only for their exact unchanged code.
        $previousSdk='C:\Projects\nmsdk-axone-sdks\07ae891f'
        foreach($module in @('Libraries\Nmsdk-PulseLib','Rdk')){
            $git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
            $before=& $git -C "$previousSdk\$module" rev-parse 'HEAD^{tree}'
            if($LASTEXITCODE){throw 'Previous library identity unavailable'}
            $after=& $git -C "$sdk\$module" rev-parse 'HEAD^{tree}'
            if($LASTEXITCODE -or $before -ne $after){throw 'Engineering library code changed'}
        }
        foreach($name in @('Tests\Integration\Libraries\Test_PulseLib_AxoneManagedTraining.cpp',
                          'Tests\Integration\Support\AxoneEvaluationLineage.h',
                          'Tests\Integration\Support\ConsoleLikeInit.h','Tests\Integration\Support\ConsoleLikeInit.cpp')){
            if((Get-FileHash -LiteralPath "$sdk\$name").Hash -ne (Get-FileHash -LiteralPath "$previousSdk\$name").Hash){throw 'Engineering fixture changed'}
        }
        $name='Tests\Integration\Libraries\Test_PulseLib_AxoneCanonicalStudy.cpp'
        $before=[IO.File]::ReadAllText("$previousSdk\$name").Replace('all-spans-local-m4-evaluation-source-v3/','all-spans-local-m4-evaluation-source-v5/').Replace('all-spans-local-m4-evaluation-v3/','all-spans-local-m4-evaluation-v5/')
        if($before -ne [IO.File]::ReadAllText("$sdk\$name")){throw 'Shared C++ changed beyond the declared v5 paths'}
        Phase 'building_sdk'
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj')
        if($LASTEXITCODE){throw 'Recovery SDK build failed'}
        $state.build_complete=$true;Save-State
    } finally {
        Seal-Terminal $setup 'setup' "prepare-$short-02" 'initialization.json'
        Seal-Terminal $buildEvidence 'build' "build-$short-01" 'build-result.json'
    }
    Phase 'preparing_execution_capsule'
    & $python -I -S -B $capsuleHelper create --data-root $data --source-runtime $runtime --execution-runtime $executionRuntime `
        --policy $policy --copies 11 --evidence $capsule
    if($LASTEXITCODE){throw 'Recovery capsule preparation failed'}
    Phase 'five_cpp_declaration_checks'
    $id="p6-shared-decoder-full-$short-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
        --source-root $sdk --runtime $executionRuntime --cache "$build\CMakeCache.txt" `
        --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-all-spans-local-m4-evaluation-admission-v5.json" `
        --data-root $data --output "$data\NativeChecks\$id" --archive-id $archive --expected-root-commit $RootCommit `
        --partition all --wall-seconds 600 --memory-bytes 4294967296
    $nativeExit=$LASTEXITCODE;Seal-Terminal "$data\NativeChecks\$id" 'native' $id 'result.json'
    if($nativeExit){throw 'New declaration admission failed'}
    $state.declaration_admission_complete=$true;Save-State
    Phase 'serial_and_ten_parallel_controls'
    $id="native-group-control-$short-execution-01";$execution="$data\Experiments\$id"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGroupControl.py" `
        --source-root $sdk --runtime $executionRuntime --cache "$build\CMakeCache.txt" --root-commit $RootCommit `
        --data-root $data --output $execution --plan-workspace-path 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-ten-control-v1/plan.json'
    $nativeExit=$LASTEXITCODE;Seal-Terminal $execution 'analysis' $id 'result.json'
    if($nativeExit){throw 'Actual group control failed; preserve every primary case'}
    Phase 'independent_control_reader'
    $analysisId="native-group-control-$short-analysis-01";$analysis="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeGroupControl.py" `
        --data-root $data --execution-pointer "$data\Seals\$id\pointer.archive.json" --archive-adapter $seal `
        --archive-adapter-sha256 $SealSha256 --output $analysis
    $readerExit=$LASTEXITCODE;Seal-Terminal $analysis 'analysis' $analysisId 'result.json'
    if($readerExit){throw 'Independent control reader failed'}
    $proof=Get-Content -LiteralPath "$analysis\result.json" -Raw|ConvertFrom-Json
    if($proof.analysis_complete -ne $true -or $proof.maximum_verified_workers -ne 10 -or $proof.windows -ne 99 -or
       $proof.all_parallel_physical_traces_equal_serial_and_legacy -ne $true){throw 'Incomplete actual control evidence'}
    & $python -I -S -B $capsuleHelper verify --data-root $data --evidence $capsule
    if($LASTEXITCODE){throw 'Execution runtime changed during controls'}
    $state.actual_ten_worker_control_complete=$true;$state.complete=$true;Phase 'controls_complete'
} catch {$state.error=$_.Exception.Message;Write-Output ($_|Out-String)}
finally {if($lock){$lock.Dispose()};$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
