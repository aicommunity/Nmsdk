[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-arbor-attachment-v1.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Arbor attachment archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous="$control\all-span-local-evaluation-admission-02";$deadline=[DateTime]::UtcNow.AddDays(7)
while($true){
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($prior.root_commit -ne '73fcb55b2439c7c1717393b53e7c42ffbcd570a6' -or
       $prior.process_id -ne $owner.process_id -or $owner.root_commit -ne $prior.root_commit){throw 'P6 admission owner replaced'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'P6 admission PID reused'}
    if($prior.finished -eq $true -and !$process){break}
    if(!$process -and $prior.finished -ne $true){throw 'P6 owner disappeared without terminal state; no repair SDK started'}
    if([DateTime]::UtcNow -gt $deadline){throw 'P6 owner is still live; no repair SDK started'}
    Start-Sleep -Seconds 15
}
# Independent engineering admission. Full P5/P6/P7 scientific acceptance is
# deliberately not claimed by running these fixture-level P8 regressions.
$parentId='p5-local-span25-full-0a8795fa-01'
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$parentId\pointer.archive.json"
if($LASTEXITCODE){throw 'Completed P5 native archive did not verify'}
$parent=Get-Content -LiteralPath "$data\NativeChecks\$parentId\result.json" -Raw|ConvertFrom-Json
if($parent.complete -ne $true -or $parent.native_checks_passed -ne $true -or $parent.expected_cases -ne 11 -or $parent.selected_test_id){throw 'Complete eleven-case P5 native execution required'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon build or model is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh arbor-attachment SDK/build namespaces required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before building'}
    if((Get-Volume -DriveLetter E).SizeRemaining -lt 20GB){throw 'Reserve 20 GiB on E before arbor-attachment admission'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch 'work/axone_timelearner/52-main-phase-dispatch' -ModuleWorkBranch 'work/axone_timelearner/52-main-phase-dispatch'
        if($LASTEXITCODE){throw 'Arbor attachment SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @(
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneTimeLearner.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneLocalTraining.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NAxoneTreeChain.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneDelayAuthority.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneTreeDependencies.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborSandbox.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborReadout.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneSharedDelayTransaction.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/AxoneArborAttachment.cpp.obj')
        if($LASTEXITCODE){throw 'Arbor attachment C++ build failed'}
    } finally {
        foreach($x in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
            @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($x.path)\$($x.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $x.path --role $x.role --seal-id $x.id
                if($LASTEXITCODE){throw 'Arbor attachment setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($x.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Arbor attachment setup/build readback failed'}
            }
        }
    }
    function Invoke-RepairGate([string]$Id,[string]$Protocol,[int]$Cases,[int]$Wall){
        & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
            --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
            --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$Protocol.json" `
            --data-root $data --output "$data\NativeChecks\$Id" --archive-id $archive --expected-root-commit $RootCommit `
            --partition all --wall-seconds $Wall --memory-bytes 4294967296
        $nativeExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$data\NativeChecks\$Id\result.json")){throw "Missing terminal native record: $Id"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$Id" --role native --seal-id $Id
        if($LASTEXITCODE){throw "Repair native sealing failed: $Id"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE -or $nativeExit){throw "Repair native gate failed; preserve original attempt: $Id"}
        $verdict=Get-Content -LiteralPath "$data\NativeChecks\$Id\result.json" -Raw|ConvertFrom-Json
        if($verdict.complete -ne $true -or $verdict.native_checks_passed -ne $true -or $verdict.expected_cases -ne $Cases -or $verdict.selected_test_id){throw "Incomplete native inventory: $Id"}
    }
    Invoke-RepairGate "main-axone-admission-full-$short-01" 'P4-main-axone-admission-v6' 9 600
    $m4="local-m4-observer-control-full-$short-01";Invoke-RepairGate $m4 'P5-local-m4-observer-control-v2' 1 3600
    $analysisId="$m4-analysis-01";$analysis="$data\Experiments\$analysisId"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalFeedbackM4Control.py" `
        --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$m4\pointer.archive.json" `
        --baseline-pointer "$data\Seals\local-m4-smoke-076e0260-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --output $analysis
    $auditExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$analysis\result.json")){throw 'M4 independent audit has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$analysis\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $analysis --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'M4 independent audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE -or $auditExit){throw 'M4 regression audit failed; preserve native and analysis attempts'}
    Invoke-RepairGate "arbor-attachment-full-$short-01" 'P8-arbor-foundations-v6' 106 3600
    # Native execution alone does not accept P8. Independent raw-trace analysis,
    # M=4 regression, attachment and shared-edit rollback remain explicit work.
} finally {if($lock){$lock.Dispose()}}
