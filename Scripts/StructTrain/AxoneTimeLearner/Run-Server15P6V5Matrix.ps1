[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExecutionRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControlRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ControlLaunchSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$BindingResultSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$InitializerSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\lineage-evaluation-v5-matrix-control-01";$binding="$control\lineage-evaluation-v5-binding-01"
$controlRoot=$ControlRootCommit;$controlSdk="C:\Projects\nmsdk-axone-sdks\$($controlRoot.Substring(0,8))"
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$short=$ExecutionRootCommit.Substring(0,8);$branch='work/axone_timelearner/93-local-evaluation-lineage-recovery'
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01"
$fullRuntime="$data\Runtime\$short-release-01";$runtime="$data\Runtime\$short-execution-01"
$matrix="$data\Experiments\local-p6-group-matrix-$short-execution-01"
$capsule="$data\Experiments\runtime-capsule-$short-01\capsule.json"
$seal="$controlSdk\Scripts\StructTrain\AxoneTimeLearner\Seal-Server15Attempt.py"
$helper="$controlSdk\Scripts\StructTrain\AxoneTimeLearner\local_evaluation_group_publication.py"
$initializer=Join-Path $PSScriptRoot 'Initialize-Server15-reference-v4.ps1'
$capsuleHelper="$control\json-evaluation-v3-auxiliary-01\runtime_execution_capsule.py"
$capsulePolicy="$control\json-evaluation-v3-auxiliary-01\runtime-capsule-v1.json"
$state=@{kind='axone_lineage_evaluation_recovery_matrix';schema_version=1;root_commit=$ExecutionRootCommit;
    control_root_commit=$controlRoot;process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');
    finished=$false;complete=$false;new_training=$false;build_complete=$false;
    evaluation_matrix_complete=$false;target_native_parallelism=10;reader_parallelism=1}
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
function Assert-RetainedClaims {
    foreach($claim in $bindingResult.previous_claims_unchanged.PSObject.Properties){
        if((Get-FileHash -LiteralPath $claim.Value.path).Hash.ToLowerInvariant() -ne $claim.Value.sha256){throw 'Retained v2/v3/v4 claim changed'}
    }
}
$lock=$null;Save-State
try {
    if((Get-FileHash -LiteralPath "$control\lineage-evaluation-memory-v5-control-01\launch.json").Hash.ToLowerInvariant() -ne $ControlLaunchSha256){throw 'Control launch identity changed'}
    $prior=Get-Content -LiteralPath "$control\lineage-evaluation-memory-v5-control-01\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$control\lineage-evaluation-memory-v5-control-01\launch.json" -Raw|ConvertFrom-Json
    if($prior.root_commit -ne $controlRoot -or $prior.finished -ne $true -or $prior.complete -ne $true -or
       $prior.actual_ten_worker_control_complete -ne $true -or $prior.process_id -ne $owner.process_id -or
       $owner.root_commit -ne $controlRoot){throw 'Actual closed v5 controls required'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -eq $owner.process_creation_utc){throw 'Control owner still live'}
    if((Get-FileHash -LiteralPath "$binding\result.json").Hash.ToLowerInvariant() -ne $BindingResultSha256){throw 'Binding result changed'}
    $bindingResult=Get-Content -LiteralPath "$binding\result.json" -Raw|ConvertFrom-Json
    if($bindingResult.analysis_complete -ne $true -or $bindingResult.root_commit -ne $controlRoot -or
       $bindingResult.generated_files -ne 57 -or @($bindingResult.previous_claims_unchanged.PSObject.Properties).Count -ne 30 -or
       $bindingResult.control_launch_sha256 -ne $ControlLaunchSha256){throw 'Complete retained-parent binding required'}
    if((Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $SealSha256 -or
       (Get-FileHash -LiteralPath $capsuleHelper).Hash -ne '616FBDDA7E3DB57D3A40D50D705AA0F0F51BEAA4B2C533D2236D96E4F5A48A19' -or
       (Get-FileHash -LiteralPath $capsulePolicy).Hash -ne '11E055EA78084CF4D4BC443B3A38095D56343D71AABF35DB711CF434CF7A151A' -or
       (Get-FileHash -LiteralPath $initializer).Hash.ToLowerInvariant() -ne $InitializerSha256){throw 'Qualified producer changed'}
    Assert-RetainedClaims;Phase 'verifying_published_runtime_configs'
    & $python -I -S -B $helper verify --objects-root $controlSdk --request "$binding\binding-publication-request.json" `
        --request-sha256 $bindingResult.publication_request_sha256 --publication "$binding\publication.json" --output "$output\verified-publication.json"
    if($LASTEXITCODE){throw 'Published v5 runtime does not match the generated binding'}
    $publication=Get-Content -LiteralPath "$output\verified-publication.json" -Raw|ConvertFrom-Json
    if($publication.execution_root_commit -ne $ExecutionRootCommit){throw 'Execution source differs from publication'}
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon model or build is active'}
    $volume=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    if($volume.FileSystem -ne 'NTFS' -or $volume.VolumeSerialNumber -ne 'CC129017' -or
       $volume.FreeSpace -lt 80GB){throw 'Expected data volume and 80 GiB reserve required'}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before building'}
    foreach($path in @($sdk,$build,$setup,$buildEvidence,$fullRuntime,$runtime,$matrix,$capsule)){
        if(Test-Path -LiteralPath $path){throw 'Fresh execution namespaces required'}
    }
    try {
        Phase 'initializing_execution_sdk'
        & $initializer -RootCommit $ExecutionRootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot $controlSdk
        if($LASTEXITCODE){throw 'Execution SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        Copy-Item -LiteralPath "$output\verified-publication.json" -Destination "$setup\verified-publication.json"
        Phase 'building_execution_sdk'
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $fullRuntime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj')
        if($LASTEXITCODE){throw 'Execution SDK build failed'}
        & $python -I -S -B $capsuleHelper create --data-root $data --source-runtime $fullRuntime --execution-runtime $runtime `
            --policy $capsulePolicy --copies 10 --evidence $capsule
        if($LASTEXITCODE){throw 'Execution capsule failed'}
        & $python -I -S -B $capsuleHelper verify --data-root $data --evidence $capsule
        if($LASTEXITCODE){throw 'Execution capsule did not verify before Native'}
        Copy-Item -LiteralPath $capsule -Destination "$buildEvidence\execution-capsule.json"
        $state.build_complete=$true;Save-State
    } finally {
        Seal-Terminal $setup 'setup' "prepare-$short-01" 'initialization.json'
        Seal-Terminal $buildEvidence 'build' "build-$short-01" 'build-result.json'
    }
    $lock.Dispose();$lock=$null
    Phase 'executing_five_ten_worker_groups'
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\run_local_evaluation_group_batch.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --root-commit $ExecutionRootCommit --data-root $data --output $matrix
    $matrixExit=$LASTEXITCODE;Seal-Terminal $matrix 'analysis' "local-p6-group-matrix-$short-execution-01" 'result.json'
    if($matrixExit){throw 'P6 matrix stopped; no automatic Native retry'}
    $result=Get-Content -LiteralPath "$matrix\result.json" -Raw|ConvertFrom-Json
    if($result.analysis_complete -ne $true -or $result.evaluation_matrix_complete -ne $true -or @($result.cases).Count -ne 50){throw 'Incomplete independent P6 matrix'}
    & $python -I -S -B $capsuleHelper verify --data-root $data --evidence $capsule
    if($LASTEXITCODE){throw 'Execution capsule changed'}
    Assert-RetainedClaims
    $state.evaluation_matrix_complete=$true;$state.complete=$true;Phase 'evaluation_matrix_independently_verified'
} catch {$state.error=$_.Exception.Message;Write-Output ($_|Out-String)}
finally {if($lock){$lock.Dispose()};$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
