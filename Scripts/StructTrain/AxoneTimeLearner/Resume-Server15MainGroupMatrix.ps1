[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PublicationHelperSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$P6ExecutionRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$P6LaunchSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if($RootCommit -ne '5c1638dd29560b806a1d551e2d5d38e741169d99'){throw 'Qualified memory-fixed P4 scientific source required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\main-group-matrix-control-08";$branch='work/axone_timelearner/77-main-group-controller'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-main-memory-recovery-v3.py"
$helper="$control\main_group_matrix_publication-main-memory-recovery-v3.py";$initializer=Join-Path $PSScriptRoot 'Initialize-Server15-reference-v4.ps1'
$qualifiedSource=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $qualifiedSource) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.p4_scientific_root -ne $RootCommit -or $preparation.main_p4_recovery_scripts_checked -ne $true -or
   $preparation.memory_admission_checked -ne $true -or $preparation.fixed_coordinator_qualified -ne $true){throw 'Qualified auxiliary P4 recovery source required'}
$capsuleHelper=Join-Path $PSScriptRoot 'runtime_execution_capsule.py'
$capsulePolicy=Join-Path $qualifiedSource 'Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\execution\runtime-capsule-v1.json'
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false';$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='Never'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
function Assert-Producers {
    foreach($record in $preparation.source_records){
        $path=Join-Path $qualifiedSource $record.workspace_path
        if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Auxiliary P4 recovery producer changed'}
    }
    if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Main matrix archive adapter changed'}
    if((Get-FileHash -LiteralPath $helper).Hash -ne $PublicationHelperSha256){throw 'Main matrix publication helper changed'}
    if((Get-FileHash -LiteralPath $initializer).Hash -ne '5E63A0F9A1E5D90FBFFC2099ACE2306ACACEA778D614A826C9BA797C5A1B7B14'){throw 'Initializer changed'}
    foreach($record in $preparation.external_p6_recovery_records){
        if((Get-Item -LiteralPath $record.path).Length -ne $record.bytes -or
           (Get-FileHash -LiteralPath $record.path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Frozen P6 startup producer changed'}
    }
}
function Assert-CompletedP6Inventory($Value,[string]$ExpectedRoot) {
    if($Value.kind -ne 'axone_local_evaluation_group_matrix_dispatch' -or $Value.root_commit -ne $ExpectedRoot -or
       $Value.analysis_complete -ne $true -or $Value.evaluation_matrix_complete -ne $true -or
       $Value.cases.Count -ne 50 -or $Value.native_groups.Count -ne 5){throw 'P6 complete fifty-case matrix required'}
    $expected=@(foreach($span in @(25,50,100,200,480)){
        foreach($initial in @('uniform','hetero')){
            foreach($method in @('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')){
                "span${span}_${initial}_${method}"
            }
        }
    })
    $actual=@($Value.cases|ForEach-Object {$_.case_id})
    $spans=@($Value.native_groups|ForEach-Object {$_.span_ms})
    if(@(Compare-Object $expected $actual).Count -ne 0 -or
       @(Compare-Object @(25,50,100,200,480) $spans).Count -ne 0){throw 'P6 exact five spans and fifty unique cases required'}
}
function Test-IntegerValue($Value) {return ($Value -is [int] -or $Value -is [long])}
function Assert-P6PredecessorRecords($Owner,$Prior,[string]$ExpectedRoot) {
    $producer='510ccec28cb7fbec7bc2ae39b91b5077d85a4923'
    if($Owner.kind -ne 'axone_P6_frozen_matrix_recovery_launch' -or
       !(Test-IntegerValue $Owner.schema_version) -or $Owner.schema_version -ne 1 -or
       $Owner.root_commit -ne $ExpectedRoot -or $Prior.root_commit -ne $ExpectedRoot -or
       !(Test-IntegerValue $Prior.schema_version) -or $Prior.schema_version -ne 1 -or
       $Owner.controller_source_commit -ne $producer -or $Prior.controller_source_commit -ne $producer -or
       $Owner.control_root_commit -ne '5a7068e2e8954cc627474e32cb85e2cb02e809a8' -or
       $Owner.previous_control -ne 'lineage-evaluation-v5-matrix-control-01' -or
       $Owner.previous_native_replayed -isnot [bool] -or $Owner.previous_native_replayed -ne $false -or
       $Owner.output -ne 'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\local-p6-group-matrix-41f4f1c4-execution-02' -or
       !(Test-IntegerValue $Owner.process_id) -or $Owner.process_id -le 0 -or
       !(Test-IntegerValue $Prior.process_id) -or $Prior.process_id -ne $Owner.process_id -or
       $Prior.kind -ne 'axone_lineage_evaluation_recovery_matrix' -or
       $Prior.new_training -isnot [bool] -or $Prior.new_training -ne $false){throw 'Recovered P6 predecessor replaced'}
    foreach($field in @('finished','complete','evaluation_matrix_complete','build_complete')){
        if($Prior.$field -isnot [bool]){throw 'Recovered P6 predecessor state type changed'}
    }
    foreach($record in @($Owner,$Prior)){
        if(!(Test-IntegerValue $record.target_native_parallelism) -or $record.target_native_parallelism -ne 10 -or
           !(Test-IntegerValue $record.reader_parallelism) -or $record.reader_parallelism -ne 1){throw 'Recovered P6 parallelism changed'}
    }
}
function Assert-ClosedP6RecoveryOwner($Launch,$Job,$Owned,$Request,$Entry) {
    if($Job.kind -ne 'axone_windows_owned_worker_result' -or !(Test-IntegerValue $Job.schema_version) -or $Job.schema_version -ne 1 -or
       $Job.ownership_scope -ne 'bound_windows_worker_job' -or
       $Job.all_processes_closed -isnot [bool] -or $Job.all_processes_closed -ne $true -or
       $Job.execution -ne 'completed' -or $Job.validity -ne 'valid' -or
       !(Test-IntegerValue $Job.returncode) -or $Job.returncode -ne 0 -or
       $Job.child_resumed -isnot [bool] -or $Job.child_resumed -ne $true -or
       $Job.descendants_terminated -isnot [bool] -or $Job.descendants_terminated -ne $false -or
       $Job.loaded_native_files_captured_by_this_wrapper -isnot [bool] -or
       $Job.loaded_native_files_captured_by_this_wrapper -ne $false){throw 'Recovered P6 owned Job not closed successfully'}
    if(!(Test-IntegerValue $Owned.pid) -or $Owned.pid -ne $Launch.process_id -or
       $Owned.suspended_until_limits_applied -isnot [bool] -or $Owned.suspended_until_limits_applied -ne $true -or
       $Owned.executable -ne 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -or
       $Job.job_name -ne $Owned.job_name -or $Job.job_name -ne $Request.job_name -or
       $Job.job_name -notmatch '^Local\\AxoneWorker-[0-9a-f-]{36}$' -or
       $Owned.creation_filetime -notmatch '^[0-9]{17,18}$' -or
       $Job.process_times.creation_filetime -cne $Owned.creation_filetime -or
       $Job.process_times.exit_filetime -notmatch '^[0-9]{17,18}$' -or
       [long]$Job.process_times.exit_filetime -le [long]$Owned.creation_filetime){throw 'Recovered P6 owned Job identity changed'}
    # Win32_Process CreationDate truncates kernel FILETIME to microseconds.
    [long]$ticks=[long]$Owned.creation_filetime
    $observed=[DateTime]::FromFileTimeUtc($ticks - ($ticks % 10)).ToString('o')
    if($observed -ne $Launch.process_creation_utc){throw 'Recovered P6 creation time changed'}
    if($Entry.path -ne 'C:\Projects\nmsdk-axone-control\p6-frozen-matrix-recovery-producers-03\Resume-Server15P6FrozenMatrix.py' -or
       $Request.entry.path -ne $Entry.path -or $Request.entry.size -ne $Entry.bytes -or
       $Request.entry.sha256 -ne $Entry.sha256 -or $Request.python.path -ne $Owned.executable -or
       $Request.working_directory -ne 'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p6-frozen-matrix-recovery-owner-01' -or
       $Request.memory_bytes -ne 22GB -or $Request.maximum_processes -ne 64 -or
       $Request.maximum_wall_seconds -ne 604800 -or $Request.arguments.Count -ne 2 -or
       $Request.arguments[0] -ne '--producer-commit' -or
       $Request.arguments[1] -ne '510ccec28cb7fbec7bc2ae39b91b5077d85a4923'){
        throw 'Recovered P6 owned Job entry or limits changed'
    }
}
function Set-ControlPhase([string]$Phase) {
    @{phase=$Phase;control_root_commit=$RootCommit;observed_utc=[DateTime]::UtcNow.ToString('o')}|
        ConvertTo-Json|Set-Content -LiteralPath "$output\progress.tmp" -Encoding UTF8
    Move-Item -LiteralPath "$output\progress.tmp" -Destination "$output\progress.json" -Force
}
function Assert-Resources {
    $volume=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    $marker=Get-Content -LiteralPath "$data\archive.root.json" -Raw|ConvertFrom-Json
    if($volume.FileSystem -ne 'NTFS' -or $volume.VolumeSerialNumber -ne 'CC129017' -or
       $marker.archive_id -ne $archive -or $marker.authoritative_root -ne $data){throw 'Main matrix data volume changed'}
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group blocks main matrix'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon model or build is active'}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before building'}
    if($volume.FreeSpace -lt 80GB){throw 'Reserve 80 GiB on E before main matrix preparation'}
}
function Seal-IfTerminal([string]$Path,[string]$Id,[string]$Role,[string]$Terminal) {
    if(Test-Path -LiteralPath "$Path\$Terminal") {
        if(!(Test-Path -LiteralPath "$data\Seals\$Id\pointer.archive.json")){
            & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $Path --role $Role --seal-id $Id
            if($LASTEXITCODE){throw "Main group matrix sealing failed: $Id"}
        }
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE){throw "Main matrix archive readback failed: $Id"}
    }
}
function Assert-LegacyPublicationPending {
    $prior="$control\main-matrix-control-01"
    if(Test-Path -LiteralPath "$prior\publication.json"){throw 'Legacy serial matrix publication conflicts with grouped execution'}
    $owner=Get-Content -LiteralPath "$prior\launch.json" -Raw|ConvertFrom-Json
    $state=Get-Content -LiteralPath "$prior\state.json" -Raw|ConvertFrom-Json
    if($owner.process_id -ne 12740 -or $owner.process_creation_utc -ne '2026-12-01T09:28:13.3991380Z' -or
       $owner.root_commit -ne '238176f69beb53f34c6f056a51d43bc3f0ebb83d' -or
       $state.process_id -ne $owner.process_id -or $state.root_commit -ne $owner.root_commit){throw 'Legacy serial matrix owner replaced'}
    $live=Get-CimInstance Win32_Process -Filter 'ProcessId=12740'
    if($live -and $live.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){$live=$null}
    if($state.finished -eq $true -and !$live -and $state.complete -ne $true -and $state.training_matrix_complete -ne $true){return}
    if(!$live){throw 'Legacy serial matrix owner disappeared without an unused terminal state'}
    $phase=Get-Content -LiteralPath "$prior\progress.json" -Raw|ConvertFrom-Json
    if($phase.phase -ne 'waiting_for_publication'){throw 'Legacy serial matrix has not released its preparation lock'}
}
Assert-Producers
$deadline=[DateTime]::UtcNow.AddDays(7)
Set-ControlPhase 'waiting_for_actual_local_p6_completion'
while($true){
    $previous="$control\lineage-evaluation-v5-matrix-control-02"
    if((Get-FileHash -LiteralPath "$previous\launch.json").Hash -ne $P6LaunchSha256){throw 'P6 launch record changed'}
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    Assert-P6PredecessorRecords $owner $prior $P6ExecutionRootCommit
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){$process=$null}
    if($prior.finished -eq $true -and !$process){
        if($prior.complete -ne $true -or $prior.evaluation_matrix_complete -ne $true -or
           $prior.build_complete -ne $true){
            throw 'P6 predecessor not complete; no P4 work started'
        }
        $ownedRoot="$data\Reviews\p6-frozen-matrix-recovery-owner-01"
        if(!(Test-Path -LiteralPath "$ownedRoot\result.json")){
            if([DateTime]::UtcNow -gt $deadline){throw 'Recovered P6 owner closure was not captured'}
            Start-Sleep -Seconds 1
            continue
        }
        $closed=Get-Content -LiteralPath "$ownedRoot\result.json" -Raw|ConvertFrom-Json
        $owned=Get-Content -LiteralPath "$ownedRoot\owned-process.json" -Raw|ConvertFrom-Json
        $request=Get-Content -LiteralPath "$ownedRoot\request.json" -Raw|ConvertFrom-Json
        Assert-ClosedP6RecoveryOwner $owner $closed $owned $request $preparation.p6_recovery_entry_record
        $p6Id="local-p6-group-matrix-$($P6ExecutionRootCommit.Substring(0,8))-execution-02"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$p6Id\pointer.archive.json"
        if($LASTEXITCODE){throw 'P6 completed matrix archive is missing or changed'}
        $p6Pointer=Get-Content -LiteralPath "$data\Seals\$p6Id\pointer.archive.json" -Raw|ConvertFrom-Json
        if($p6Pointer.attempt_relative -ne "Experiments/$p6Id" -or $p6Pointer.status.role -ne 'analysis' -or
           $p6Pointer.status.analysis_complete -ne $true){throw 'P6 predecessor matrix pointer scope changed'}
        $p6=Get-Content -LiteralPath "$data\Experiments\$p6Id\result.json" -Raw|ConvertFrom-Json
        Assert-CompletedP6Inventory $p6 $P6ExecutionRootCommit
        break
    }
    if(!$process -and $prior.finished -ne $true){throw 'P6 predecessor disappeared without terminal state'}
    if([DateTime]::UtcNow -gt $deadline){throw 'P6 completion wait expired; no P4 work started'}
    Start-Sleep -Seconds 15
}
$previous="$control\native-group-ten-control-02"
Set-ControlPhase 'waiting_for_actual_ten_worker_control'
while($true) {
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($owner.root_commit -ne '039cc70ef5406b62e54f9e1208ce9a4a7dc756f1' -or $prior.root_commit -ne $owner.root_commit -or
       $owner.process_id -ne 2960 -or $prior.process_id -ne 2960 -or
       $owner.process_creation_utc -ne '2026-12-01T17:37:50.1680140Z' -or
       $owner.controller_source_commit -ne '4abe34bc3fc22b230c33241d13ac98ff2c1a93a7'){throw 'Ten-worker predecessor replaced'}
    $process=Get-CimInstance Win32_Process -Filter 'ProcessId=2960'
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){$process=$null}
    if($prior.finished -eq $true -and !$process){
        if($prior.complete -ne $true -or $prior.native_controls_complete -ne $true -or
           $prior.independent_physical_parity_accepted -ne $true){throw 'Actual ten-worker control did not pass; no group authoring started'}
        break
    }
    if(!$process -and $prior.finished -ne $true){throw 'Resource predecessor disappeared without terminal state'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Resource predecessor wait expired; no main matrix work started'}
    Start-Sleep -Seconds 15
}
$short=$RootCommit.Substring(0,8);$authoring="C:\Projects\nmsdk-axone-group-authoring\$short"
$setup="$data\Setup\prepare-main-group-authoring-$short-01";$generated="$output\generated";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    Assert-Producers;Assert-LegacyPublicationPending;Assert-Resources
    foreach($path in @($authoring,$setup,$generated)){if(Test-Path -LiteralPath $path){throw 'Fresh main matrix authoring namespaces required'}}
    # Independently require the actual P4 admission and nine-window M4 parity.
    $admission="$data\Seals\main-axone-admission-full-2e062a6f-01\pointer.archive.json"
    $m4Id='local-m4-observer-control-full-2e062a6f-01-analysis-01'
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$m4Id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Required M4 parity archive is missing or changed'}
    $m4Pointer=Get-Content -LiteralPath "$data\Seals\$m4Id\pointer.archive.json" -Raw|ConvertFrom-Json
    if($m4Pointer.attempt_relative -ne "Experiments/$m4Id" -or $m4Pointer.status.role -ne 'analysis' -or
       $m4Pointer.status.analysis_complete -ne $true){throw 'Required M4 parity pointer has a different scope'}
    $m4=Get-Content -LiteralPath "$data\Experiments\$m4Id\result.json" -Raw|ConvertFrom-Json
    if($m4.kind -ne 'axone_local_feedback_m4_control_analysis' -or $m4.analysis_complete -ne $true -or $m4.windows -ne 9 -or
       $m4.source_commit -ne '2e062a6f901144f91a81a82396f0f8a24e550445' -or
       $m4.baseline_manifest_sha256 -ne '688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9'){throw 'Required M4 parity audit was not accepted'}
    Set-ControlPhase 'initializing_authoring_clone'
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $authoring -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\5c1638dd' `
            -SupplementalReferenceRoot 'C:\Projects\nmsdk-axone-timelearner'
        if($LASTEXITCODE){throw 'Main matrix authoring clone initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
    } finally {Seal-IfTerminal $setup "prepare-main-group-authoring-$short-01" 'setup' 'initialization.json'}
    Set-ControlPhase 'binding_260_ten_worker_conditions'
    $bindingPreference=$ErrorActionPreference
    try {
    $ErrorActionPreference='Continue'
    & $python -I -S -B "$authoring\Scripts\StructTrain\AxoneTimeLearner\bind_main_axone_training.py" `
        --source-root $authoring --objects-root $authoring --root-commit $RootCommit --data-root $data `
        --admission-pointer $admission --capacity-directory "$control\main-capacity-v1" --output-root $generated --ten-workers `
        1> "$output\binding.stdout.log" 2> "$output\binding.stderr.log"
    $bindingExit=$LASTEXITCODE
    } finally {$ErrorActionPreference=$bindingPreference}
    if($bindingExit){throw "Main matrix binding failed; see $output\binding.stderr.log; no publication or build started"}
    & $python -I -S -B $helper prepare --source-root $authoring --root-commit $RootCommit --generated-root $generated `
        --output "$output\binding-publication-request.json"
    if($LASTEXITCODE){throw 'Main matrix generated publication request failed'}
    $requestSha=(Get-FileHash -LiteralPath "$output\binding-publication-request.json").Hash.ToLowerInvariant()
} finally {if($lock){$lock.Dispose();$lock=$null}}
# .15 has no working push credentials. Publication is performed by the local
# authoring clone and origin; this wait retains neither the common lock nor SDK.
Set-ControlPhase 'waiting_for_publication'
$deadline=[DateTime]::UtcNow.AddDays(7)
while(!(Test-Path -LiteralPath "$output\publication.json")) {
    if([DateTime]::UtcNow -gt $deadline){throw 'Publication wait expired; no execution SDK or model was started'}
    Start-Sleep -Seconds 15
}
Assert-Producers
& $python -I -S -B $helper verify --objects-root $authoring --request "$output\binding-publication-request.json" `
    --request-sha256 $requestSha --publication "$output\publication.json" --output "$output\verified-publication.json"
if($LASTEXITCODE){throw 'Published main matrix differs from the generated binding'}
$publication=Get-Content -LiteralPath "$output\verified-publication.json" -Raw|ConvertFrom-Json
$executionRoot=$publication.execution_root_commit;$executionShort=$executionRoot.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$executionShort";$build="C:\Projects\nmsdk-axone-builds\$executionShort-release-01"
$runtime="$data\Runtime\$executionShort-release-01";$setup="$data\Setup\prepare-$executionShort-01"
$buildEvidence="$data\Builds\build-$executionShort-01"
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    Assert-LegacyPublicationPending;Assert-Resources
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh execution SDK/build namespaces required'}}
    Set-ControlPhase 'initializing_execution_sdk'
    try {
        & $initializer -RootCommit $executionRoot -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot $authoring
        if($LASTEXITCODE){throw 'Main matrix execution SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        Copy-Item -LiteralPath "$output\verified-publication.json" -Destination "$setup\verified-publication.json"
        Set-ControlPhase 'building_execution_sdk'
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @(
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj')
        if($LASTEXITCODE){throw 'Main matrix execution C++ build failed'}
        $fullRuntime=$runtime;$runtime="$data\Runtime\$executionShort-execution-01"
        Set-ControlPhase 'preparing_execution_capsule'
        $capsule="$data\Experiments\runtime-capsule-$executionShort-01\capsule.json"
        & $python -I -S -B $capsuleHelper create --data-root $data --source-runtime $fullRuntime `
            --execution-runtime $runtime --policy $capsulePolicy --copies 10 --evidence $capsule
        if($LASTEXITCODE){throw 'P4 execution capsule creation failed'}
        & $python -I -S -B $capsuleHelper verify --data-root $data --evidence $capsule
        if($LASTEXITCODE){throw 'P4 execution capsule verification failed'}
        Copy-Item -LiteralPath $capsule -Destination "$buildEvidence\execution-capsule.json"
        @{controller_source_commit=$ControllerSourceCommit;scientific_control_root_commit=$RootCommit;
          capsule_helper_sha256=(Get-FileHash -LiteralPath $capsuleHelper).Hash.ToLowerInvariant()}|
            ConvertTo-Json|Set-Content -LiteralPath "$buildEvidence\auxiliary-controller-source.json" -Encoding UTF8
    } finally {
        Seal-IfTerminal $setup "prepare-$executionShort-01" 'setup' 'initialization.json'
        Seal-IfTerminal $buildEvidence "build-$executionShort-01" 'build' 'build-result.json'
    }
} finally {if($lock){$lock.Dispose();$lock=$null}}
# Each case takes the resource lock itself. Holding it here would deadlock.
Assert-LegacyPublicationPending
Set-ControlPhase 'executing_ten_worker_groups_6_then_20'
$matrix="$data\Experiments\main-group-matrix-$executionShort-execution-01"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\run_main_group_batch.py" `
    --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --root-commit $executionRoot --data-root $data `
    --output $matrix
$matrixExit=$LASTEXITCODE
Seal-IfTerminal $matrix "main-group-matrix-$executionShort-execution-01" 'analysis' 'result.json'
if($matrixExit){throw 'Main group matrix stopped; inspect primary claims and archives before any recovery'}
Set-ControlPhase 'training_matrix_closed_independent_evaluation_pending'
