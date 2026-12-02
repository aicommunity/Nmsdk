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
if($RootCommit -ne '696fc1a72bd6e5be97ed305c82c7c4689e32df1d'){throw 'Qualified P4 scientific source required'}
if($P6ExecutionRootCommit -ne 'e61b9117958195a44f1b07d0f298c6d9ad79cb84'){throw 'Published P6 v4 scientific source required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\main-group-matrix-control-05";$branch='work/axone_timelearner/77-main-group-controller'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-main-group-matrix-control-v2.py"
$helper="$control\main_group_matrix_publication-main-recovery-v2.py";$initializer=Join-Path $PSScriptRoot 'Initialize-Server15-reference-v2.ps1'
$qualifiedSource=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $qualifiedSource) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.p4_scientific_root -ne $RootCommit -or $preparation.main_p4_recovery_scripts_checked -ne $true -or
   $preparation.memory_admission_checked -ne $true){throw 'Qualified auxiliary P4 recovery source required'}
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
    if((Get-FileHash -LiteralPath $initializer).Hash -ne '44EE67300BFF97729CF711D96A0BFA191471117F0FDF18027EF753420D8B99FB'){throw 'Initializer changed'}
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
    $previous="$control\lineage-evaluation-v4-matrix-control-01"
    if((Get-FileHash -LiteralPath "$previous\launch.json").Hash -ne $P6LaunchSha256){throw 'P6 launch record changed'}
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($owner.root_commit -ne $P6ExecutionRootCommit -or $prior.root_commit -ne $owner.root_commit -or
       $prior.kind -ne 'axone_lineage_evaluation_recovery_matrix' -or
       $prior.process_id -ne $owner.process_id -or $prior.new_training -ne $false){throw 'P6 predecessor replaced'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){$process=$null}
    if($prior.finished -eq $true -and !$process){
        if($prior.complete -ne $true -or $prior.evaluation_matrix_complete -ne $true -or
           $prior.build_complete -ne $true -or $prior.control_root_commit -ne 'f7fd5c1efa3e217e652997831732f3a4b00bb38c'){
            throw 'P6 predecessor not complete; no P4 work started'
        }
        $p6Id="local-p6-group-matrix-$($P6ExecutionRootCommit.Substring(0,8))-execution-01"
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
            -RootBranch $branch -ModuleWorkBranch $branch -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\e61b9117'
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
