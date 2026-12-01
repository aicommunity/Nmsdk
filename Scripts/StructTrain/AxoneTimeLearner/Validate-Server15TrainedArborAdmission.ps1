[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\trained-arbor-admission-01";$previous="$control\native-group-control-01"
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15TrainedArborAdmission-v1.py"
$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Trained arbor archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false';$env:GIT_OPTIONAL_LOCKS='0'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
function Set-ControlPhase([string]$Phase){
    @{phase=$Phase;root_commit=$RootCommit;observed_utc=[DateTime]::UtcNow.ToString('o')}|
        ConvertTo-Json|Set-Content -LiteralPath "$output\progress.json" -Encoding UTF8
}
Set-ControlPhase 'waiting_native_group_control_owner'
$deadline=[DateTime]::UtcNow.AddDays(7)
while($true){
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($prior.root_commit -ne '81fd8c94f94458ffc55f9117ff47cf6ae66ca53f' -or
       $owner.root_commit -ne $prior.root_commit -or $prior.process_id -ne 4880 -or $owner.process_id -ne 4880 -or
       $owner.process_creation_utc -ne '2026-12-01T01:38:42.5591740Z'){throw 'Native control predecessor replaced'}
    $process=Get-CimInstance Win32_Process -Filter 'ProcessId=4880'
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'Native control PID reused'}
    if($prior.finished -eq $true -and !$process){
        # A negative predecessor remains negative. It does not prevent a
        # separate component check once its processes and resources are closed.
        Copy-Item -LiteralPath "$previous\state.json" -Destination "$output\predecessor-terminal.json"
        Copy-Item -LiteralPath "$previous\launch.json" -Destination "$output\predecessor-launch.json"
        break
    }
    if(!$process -and $prior.finished -ne $true){throw 'Predecessor disappeared without terminal state'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Predecessor remains live; no new SDK started'}
    Start-Sleep -Seconds 15
}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group blocks admission'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon model or build is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh trained-arbor SDK/build required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before building'}
    if((Get-Volume -DriveLetter E).SizeRemaining -lt 80GB){throw 'Reserve 80 GiB on E before admission'}
    Set-ControlPhase 'preparing_frozen_sdk'
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch 'work/axone_timelearner/60-trained-arbor-admission' -ModuleWorkBranch 'work/axone_timelearner/60-trained-arbor-admission'
        if($LASTEXITCODE){throw 'Trained arbor SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        Set-ControlPhase 'building_component_and_decoder'
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @(
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj')
        if($LASTEXITCODE){throw 'Trained arbor C++ build failed'}
    } finally {
        foreach($item in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
                          @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($item.path)\$($item.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $item.path --role $item.role --seal-id $item.id
                if($LASTEXITCODE){throw 'Trained arbor setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($item.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Trained arbor setup/build readback failed'}
            }
        }
    }
    $pointers=@()
    foreach($item in @(
        @{id="trained-arbor-decoder-full-$short-01";protocol='P8-trained-arbor-transfer-admission-v1';cases=5;phase='checking_fifty_source_declarations'},
        @{id="single-arbor-binding-full-$short-01";protocol='P8-single-receiver-arbor-binding-v1';cases=8;phase='checking_binding_and_waveforms'})){
        Set-ControlPhase $item.phase
        $attempt="$data\NativeChecks\$($item.id)"
        & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
            --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
            --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$($item.protocol).json" `
            --data-root $data --output $attempt --archive-id $archive --expected-root-commit $RootCommit `
            --partition all --wall-seconds 600 --memory-bytes 4294967296
        $nativeExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$attempt\result.json")){throw 'Missing trained arbor native terminal record'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $attempt --role native --seal-id $item.id
        if($LASTEXITCODE){throw 'Trained arbor native sealing failed'}
        $pointer="$data\Seals\$($item.id)\pointer.archive.json"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
        if($LASTEXITCODE -or $nativeExit){throw 'Trained arbor native check failed; preserve this attempt'}
        $verdict=Get-Content -LiteralPath "$attempt\result.json" -Raw|ConvertFrom-Json
        if($verdict.complete -ne $true -or $verdict.native_checks_passed -ne $true -or
           $verdict.expected_cases -ne $item.cases -or $verdict.selected_test_id){throw 'Incomplete trained arbor native inventory'}
        $pointers+=@{protocol=$item.protocol;cases=$item.cases;pointer=$pointer}
    }
    @{kind='axone_trained_arbor_component_admission';schema_version=1;root_commit=$RootCommit;
        component_and_decoder_checks_passed=$true;native_cases=13;pointers=$pointers;
        trained_M4_transfer_executed=$false;independent_transfer_analysis_complete=$false;scientific_matrix_complete=$false}|
        ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\admission.json" -Encoding UTF8
    Set-ControlPhase 'completed_component_and_decoder_checks'
} finally {if($lock){$lock.Dispose()}}
