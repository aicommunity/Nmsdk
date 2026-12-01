[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [switch]$TenWorkers
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-native-group-control-v1.py"
if($TenWorkers){$seal="$control\Seal-Server15Attempt-ten-worker-control-v1.py"}
$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Native group archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false';$env:GIT_OPTIONAL_LOCKS='0'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous="$control\arbor-attachment-engineering-04";$deadline=[DateTime]::UtcNow.AddDays(7)
$sequence='native-group-control-01';$branch='work/axone_timelearner/58-native-group-control'
if($TenWorkers){$previous="$control\trained-arbor-admission-01";$sequence='native-group-ten-control-01';$branch='work/axone_timelearner/74-ten-worker-control'}
function Set-ControlPhase([string]$Phase){
    @{phase=$Phase;root_commit=$RootCommit;observed_utc=[DateTime]::UtcNow.ToString('o')}|
        ConvertTo-Json|Set-Content -LiteralPath "$control\$sequence\progress.json" -Encoding UTF8
}
Set-ControlPhase 'waiting_engineering_predecessor'
while($true){
    $prior=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($TenWorkers -and ($owner.process_id -ne 16508 -or $owner.process_creation_utc -ne '2026-12-01T05:58:50.9309030Z')){throw 'Trained-arbor resource predecessor replaced'}
    $expectedRoot='2e062a6f901144f91a81a82396f0f8a24e550445'
    if($TenWorkers){$expectedRoot='79f35f27e9b072db006e776e015759c3a994beba'}
    if($prior.root_commit -ne $expectedRoot -or
       $prior.process_id -ne $owner.process_id -or $owner.root_commit -ne $prior.root_commit){throw 'Engineering predecessor replaced'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'Engineering PID reused'}
    if($prior.finished -eq $true -and !$process){
        if(!$TenWorkers -and ($prior.complete -ne $true -or $prior.m4_independent_analysis_complete -ne $true)){throw 'Engineering predecessor did not pass; no group SDK started'}
        break
    }
    if(!$process -and $prior.finished -ne $true){throw 'Engineering owner disappeared without terminal state'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Engineering predecessor is still live; no group SDK started'}
    Start-Sleep -Seconds 15
}
if($TenWorkers){
    # P4 binds first, then waits for publication without holding the common lock.
    # Keep its publication pending until this ten-worker control has closed.
    Set-ControlPhase 'waiting_for_main_publication_checkpoint'
    while($true){
        $p4="$control\main-matrix-control-01"
        $state=Get-Content -LiteralPath "$p4\state.json" -Raw|ConvertFrom-Json
        $owner=Get-Content -LiteralPath "$p4\launch.json" -Raw|ConvertFrom-Json
        if($owner.process_id -ne 12740 -or $owner.process_creation_utc -ne '2026-12-01T09:28:13.3991380Z' -or
           $owner.root_commit -ne '238176f69beb53f34c6f056a51d43bc3f0ebb83d'){throw 'Main publication owner replaced'}
        $live=Get-CimInstance Win32_Process -Filter 'ProcessId=12740'
        if($live -and $live.CreationDate.ToUniversalTime().ToString('o') -ne $owner.process_creation_utc){throw 'Main publication PID reused'}
        if($state.finished -eq $true -and !$live){break}
        if(!$live){throw 'Main publication owner missing without terminal state'}
        $phase=Get-Content -LiteralPath "$p4\progress.json" -Raw|ConvertFrom-Json
        if($phase.phase -eq 'waiting_for_publication' -and !(Test-Path -LiteralPath "$p4\publication.json")){break}
        if([DateTime]::UtcNow -gt $deadline){throw 'Main publication checkpoint wait expired'}
        Start-Sleep -Seconds 15
    }
}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01";$lock=$null
try {
    Set-ControlPhase 'preparing_sdk'
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group blocks a new build'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon build or model is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh native group SDK/build required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before building'}
    if((Get-Volume -DriveLetter E).SizeRemaining -lt 80GB){throw 'Reserve 80 GiB on E before controls'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $branch -ModuleWorkBranch $branch
        if($LASTEXITCODE){throw 'Native group SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @(
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/NNeuronAxoneTimeLearner.cpp.obj')
        if($LASTEXITCODE){throw 'Native group C++ build failed'}
    } finally {
        foreach($item in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
                          @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($item.path)\$($item.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $item.path --role $item.role --seal-id $item.id
                if($LASTEXITCODE){throw 'Native group setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($item.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Native group setup/build readback failed'}
            }
        }
    }
    $execution="$data\Experiments\native-group-control-$short-execution-01"
    Set-ControlPhase 'serial_and_parallel_controls'
    $plan='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-control-v1/plan.json'
    if($TenWorkers){$plan='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-ten-control-v1/plan.json'}
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGroupControl.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --root-commit $RootCommit --data-root $data --output $execution --plan-workspace-path $plan
    $executionExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$execution\result.json")){throw 'Native group execution has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$execution\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $execution --role analysis --seal-id "native-group-control-$short-execution-01"
    if($LASTEXITCODE){throw 'Native group execution sealing failed'}
    $pointer="$data\Seals\native-group-control-$short-execution-01\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE -or $executionExit){throw 'Native group execution failed; preserve every case'}
    $analysis="$data\Experiments\native-group-control-$short-analysis-01"
    Set-ControlPhase 'independent_physical_parity_audit'
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeGroupControl.py" `
        --data-root $data --execution-pointer $pointer --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --output $analysis
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$analysis\result.json")){throw 'Native group independent audit terminal missing'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $analysis --role analysis --seal-id "native-group-control-$short-analysis-01"
    if($LASTEXITCODE){throw 'Native group independent audit sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\native-group-control-$short-analysis-01\pointer.archive.json"
    if($LASTEXITCODE -or $analysisExit){throw 'Native group physical parity audit failed'}
    Set-ControlPhase 'completed_m4_control_parity'
} finally {if($lock){$lock.Dispose()}}
