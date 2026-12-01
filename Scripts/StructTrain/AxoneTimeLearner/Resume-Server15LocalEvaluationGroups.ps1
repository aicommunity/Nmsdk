[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PublicationHelperSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if($RootCommit -ne '17867dbdc49305041e8538c5a71d23c0839ae37b'){throw 'Preserve the qualified P6 branch 81 scientific source'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\local-evaluation-group-matrix-control-06";$branch='work/axone_timelearner/81-local-evaluation-group-controller'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-local-p6-group-control-v1.py"
$helper="$control\local_evaluation_group_publication-v2.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
$qualifiedSource=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $qualifiedSource) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.p6_scientific_root -ne $RootCommit -or
   $preparation.local_memory_admission_checked -ne $true -or
   $preparation.rebinding_publication_checked -ne $true -or
   $preparation.local_p6_recovery_scripts_checked -ne $true -or
   $preparation.existing_shared_decoder_admission_checked -ne $true){throw 'Qualified auxiliary P6 recovery source and real decoder admission required'}
$capsuleHelper=Join-Path $PSScriptRoot 'runtime_execution_capsule.py'
$capsulePolicy=Join-Path $qualifiedSource 'Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\execution\runtime-capsule-v1.json'
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false';$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='Never'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
function Assert-Producers {
    if(Test-Path -LiteralPath "$control\local-evaluation-group-matrix-control-05\publication.json"){throw 'Superseded P6 queue 05 must remain unpublished'}
    foreach($record in $preparation.source_records){
        $path=Join-Path $qualifiedSource $record.workspace_path
        if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Auxiliary P6 recovery producer changed'}
    }
    if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Local P6 matrix archive adapter changed'}
    if((Get-FileHash -LiteralPath $helper).Hash -ne $PublicationHelperSha256){throw 'Local P6 matrix publication helper changed'}
    if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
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
       $marker.archive_id -ne $archive -or $marker.authoritative_root -ne $data){throw 'Local P6 matrix data volume changed'}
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
            if($LASTEXITCODE){throw "Local P6 group matrix sealing failed: $Id"}
        }
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE){throw "Local P6 matrix archive readback failed: $Id"}
    }
}
function Test-MainPublicationPending {
    $prior="$control\main-group-matrix-control-01"
    if(Test-Path -LiteralPath "$prior\publication.json"){throw 'Published P4 group matrix conflicts with the P6 resource sequence'}
    $owner=Get-Content -LiteralPath "$prior\launch.json" -Raw|ConvertFrom-Json
    $state=Get-Content -LiteralPath "$prior\state.json" -Raw|ConvertFrom-Json
    if($owner.process_id -ne 13184 -or $owner.process_creation_utc -ne '2026-12-01T11:52:56.3482300Z' -or
       $owner.root_commit -ne 'da28fd52a4c1d83988f20a002fd9f0e66f147ec3' -or
       $state.process_id -ne $owner.process_id -or $state.root_commit -ne $owner.root_commit){throw 'P4 group matrix owner replaced'}
    $live=Get-CimInstance Win32_Process -Filter 'ProcessId=13184'
    if($live -and $live.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'P4 matrix PID reused'}
    if($state.finished -eq $true -and !$live -and $state.complete -ne $true -and $state.training_matrix_complete -ne $true){return $true}
    if(!$live){throw 'P4 matrix owner disappeared without an unused terminal state'}
    $phase=Get-Content -LiteralPath "$prior\progress.json" -Raw|ConvertFrom-Json
    return ($phase.phase -eq 'waiting_for_publication')
}
function Assert-MainPublicationPending {
    if(!(Test-MainPublicationPending)){throw 'P4 matrix has not released its authoring resource lock'}
}
Assert-Producers
$previous="$control\native-group-ten-control-02";$deadline=[DateTime]::UtcNow.AddDays(7)
Set-ControlPhase 'waiting_for_actual_ten_worker_control'
while($true) {
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($owner.root_commit -ne '039cc70ef5406b62e54f9e1208ce9a4a7dc756f1' -or $prior.root_commit -ne $owner.root_commit -or
       $owner.process_id -ne 2960 -or $prior.process_id -ne 2960 -or
       $owner.process_creation_utc -ne '2026-12-01T17:37:50.1680140Z' -or
       $owner.controller_source_commit -ne '4abe34bc3fc22b230c33241d13ac98ff2c1a93a7'){throw 'Recovered ten-worker predecessor replaced'}
    $process=Get-CimInstance Win32_Process -Filter 'ProcessId=2960'
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'Resource predecessor PID reused'}
    if($prior.finished -eq $true -and !$process){
        if($prior.complete -ne $true -or $prior.native_controls_complete -ne $true -or
           $prior.independent_physical_parity_accepted -ne $true){throw 'Actual ten-worker control did not pass; no group authoring started'}
        break
    }
    if(!$process -and $prior.finished -ne $true){throw 'Resource predecessor disappeared without terminal state'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Resource predecessor wait expired; no main matrix work started'}
    Start-Sleep -Seconds 15
}
Set-ControlPhase 'waiting_for_main_group_authoring_to_release_resources'
while(!(Test-MainPublicationPending)) {
    if([DateTime]::UtcNow -gt $deadline){throw 'P4 authoring wait expired; no local P6 work started'}
    Start-Sleep -Seconds 15
}
$short=$RootCommit.Substring(0,8);$authoring="C:\Projects\nmsdk-axone-local-p6-authoring\$short"
$setup="$data\Setup\prepare-local-p6-authoring-$short-01";$generated="$output\generated";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    Assert-Producers;Assert-MainPublicationPending;Assert-Resources
    foreach($path in @($authoring,$setup,$generated)){if(Test-Path -LiteralPath $path){throw 'Fresh main matrix authoring namespaces required'}}
    # The actual ten-control SDK contains the identical five P6 decoder checks.
    $decoderRoot='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1';$decoderShort='039cc70e'
    $decoderSdk="C:\Projects\nmsdk-axone-sdks\$decoderShort"
    $decoderRuntime="$data\Runtime\039cc70e-execution-01"
    $decoderBuild="C:\Projects\nmsdk-axone-builds\$decoderShort-release-01"
    $decoderId='p6-shared-decoder-full-039cc70e-02'
    $admission="$data\Seals\$decoderId\pointer.archive.json"
    Set-ControlPhase 'verifying_five_completed_shared_profile_decoder_checks'
    & $python -I -S -B $capsuleHelper verify --data-root $data --evidence "$data\Experiments\runtime-capsule-039cc70e-01\capsule.json"
    if($LASTEXITCODE){throw 'Shared decoder execution capsule changed'}
    if(!(Test-Path -LiteralPath $admission)){throw 'Existing actual decoder admission required; this recovery never reruns it'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $admission
    if($LASTEXITCODE){throw 'Actual decoder admission archive changed'}
    $decoder=Get-Content -LiteralPath "$data\NativeChecks\$decoderId\result.json" -Raw|ConvertFrom-Json
    if($decoder.complete -ne $true -or $decoder.native_checks_passed -ne $true -or $decoder.expected_cases -ne 5 -or
       $null -ne $decoder.selected_test_id -or $decoder.source_commit -ne $decoderRoot){throw 'Complete five-case actual decoder admission required'}
    Set-ControlPhase 'initializing_authoring_clone'
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $authoring -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch
        if($LASTEXITCODE){throw 'Local P6 matrix authoring clone initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
    } finally {Seal-IfTerminal $setup "prepare-local-p6-authoring-$short-01" 'setup' 'initialization.json'}
    Set-ControlPhase 'binding_fifty_local_evaluation_conditions'
    $trainingNative=@();$trainingAnalysis=@()
    foreach($span in @(25,50,100,200,480)){
        $parent="p5-local-span$span-full-0a8795fa-01"
        $trainingNative+="$data\Seals\$parent\pointer.archive.json"
        $number=if($span -eq 25){'03'}else{'01'}
        $trainingAnalysis+="$data\Seals\$parent-analysis-$number\pointer.archive.json"
    }
    # Windows PowerShell otherwise promotes the first native stderr line to a
    # terminating error before the complete traceback reaches its saved log.
    $bindingPreference=$ErrorActionPreference
    try {
    $ErrorActionPreference='Continue'
    & $python -I -S -B "$authoring\Scripts\StructTrain\AxoneTimeLearner\all_span_local_evaluation.py" bind `
        --source-root $authoring --objects-root $authoring --root-commit $RootCommit --data-root $data `
        --admission-pointer $admission --capacity-directory "$control\main-capacity-v1" --output-root $generated --ten-workers `
        --cold-analysis-pointer "$data\Seals\p5-all-spans-cold-full-0a8795fa-01-analysis-01\pointer.archive.json" `
        --training-native-pointers $trainingNative --training-analysis-pointers $trainingAnalysis `
        1> "$output\binding.stdout.log" 2> "$output\binding.stderr.log"
    $bindingExit=$LASTEXITCODE
    } finally {$ErrorActionPreference=$bindingPreference}
    if($bindingExit){throw "Local P6 matrix binding failed; see $output\binding.stderr.log; no publication or build started"}
    & $python -I -S -B $helper prepare --source-root $authoring --root-commit $RootCommit --generated-root $generated `
        --output "$output\binding-publication-request.json"
    if($LASTEXITCODE){throw 'Local P6 matrix generated publication request failed'}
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
    Assert-MainPublicationPending;Assert-Resources
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh execution SDK/build namespaces required'}}
    Set-ControlPhase 'initializing_execution_sdk'
    try {
        & $initializer -RootCommit $executionRoot -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch
        if($LASTEXITCODE){throw 'Local P6 matrix execution SDK initialization failed'}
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
        if($LASTEXITCODE){throw 'Local P6 matrix execution C++ build failed'}
        $fullRuntime=$runtime;$runtime="$data\Runtime\$executionShort-execution-01"
        Set-ControlPhase 'preparing_execution_capsule'
        $capsule="$data\Experiments\runtime-capsule-$executionShort-01\capsule.json"
        & $python -I -S -B $capsuleHelper create --data-root $data --source-runtime $fullRuntime `
            --execution-runtime $runtime --policy $capsulePolicy --copies 10 --evidence $capsule
        if($LASTEXITCODE){throw 'Local P6 execution capsule creation failed'}
        & $python -I -S -B $capsuleHelper verify --data-root $data --evidence $capsule
        if($LASTEXITCODE){throw 'Local P6 execution capsule verification failed'}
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
Assert-MainPublicationPending
Set-ControlPhase 'executing_five_ten_worker_local_evaluation_groups'
$matrix="$data\Experiments\local-p6-group-matrix-$executionShort-execution-01"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\run_local_evaluation_group_batch.py" `
    --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --root-commit $executionRoot --data-root $data `
    --output $matrix
$matrixExit=$LASTEXITCODE
Seal-IfTerminal $matrix "local-p6-group-matrix-$executionShort-execution-01" 'analysis' 'result.json'
if($matrixExit){throw 'Local P6 group matrix stopped; inspect primary claims and archives before any recovery'}
Set-ControlPhase 'local_evaluation_matrix_independently_verified'
