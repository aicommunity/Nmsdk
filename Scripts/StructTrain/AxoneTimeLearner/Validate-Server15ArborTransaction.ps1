[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-arbor-transaction-v1.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Arbor transaction archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous="$control\long-stream-readout-admission-01"
$launch=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
if($launch.root_commit -ne '32ffa4481115d81e721b991b6bee29291c6b8c8b' -or $launch.process_id -ne 3292){throw 'Unexpected long-stream queue owner'}
$deadline=[DateTime]::UtcNow.AddDays(7);$readFailures=0
while($true){
    try {$state=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json;$readFailures=0}
    catch {if(++$readFailures -ge 5){throw};Start-Sleep -Seconds 5;continue}
    if($state.root_commit -ne $launch.root_commit -or $state.process_id -ne $launch.process_id){throw 'Long-stream parent identity changed'}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($launch.process_id)";$alive=$false
    if($process -and $process.CreationDate.ToUniversalTime() -eq [DateTime]::Parse($launch.process_creation_utc).ToUniversalTime() -and
       $process.CommandLine -match ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){
        $body=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]));$alive=($body -ceq $launch.wrapper)
    }
    if($state.finished -eq $true -and !$alive){
        if($state.complete -ne $true){throw 'Long-stream verification failed; no arbor-transaction SDK/build/model started'}
        break
    }
    if(!$alive){throw 'Long-stream owner missing without an accepted terminal state; inspect without retrying models'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Parent remains live; arbor-transaction admission has not started'}
    Start-Sleep -Seconds 5
}
$parentId='long-stream-readout-full-32ffa448-01'
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$parentId\pointer.archive.json"
if($LASTEXITCODE){throw 'Long-stream native archive did not verify'}
$parent=Get-Content -LiteralPath "$data\NativeChecks\$parentId\result.json" -Raw|ConvertFrom-Json
if($parent.complete -ne $true -or $parent.native_checks_passed -ne $true -or $parent.expected_cases -ne 10 -or $parent.selected_test_id){throw 'Complete ten-case long-stream verification required'}
$parentAnalysisId="$parentId-analysis-01"
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$parentAnalysisId\pointer.archive.json"
if($LASTEXITCODE){throw 'Long-stream independent analysis archive did not verify'}
$parentAnalysis=Get-Content -LiteralPath "$data\Experiments\$parentAnalysisId\result.json" -Raw|ConvertFrom-Json
if($parentAnalysis.kind -ne 'axone_long_stream_readout_analysis' -or $parentAnalysis.analysis_complete -ne $true -or
    $parentAnalysis.native_cases -ne 10 -or $parentAnalysis.completed_windows -ne 3){throw 'Complete independent long-stream analysis required'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01";$lock=$null
try {
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon build or model is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh arbor-transaction SDK/build namespaces required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before building'}
    if((Get-Volume -DriveLetter E).SizeRemaining -lt 20GB){throw 'Reserve 20 GiB on E before arbor-transaction admission'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch 'work/axone_timelearner/48-shared-delay-transaction' -ModuleWorkBranch 'work/axone_timelearner/48-shared-delay-transaction'
        if($LASTEXITCODE){throw 'Arbor transaction SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneNativeProbe.cpp.obj')
        if($LASTEXITCODE){throw 'Arbor transaction C++ build failed'}
    } finally {
        foreach($x in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
            @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($x.path)\$($x.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $x.path --role $x.role --seal-id $x.id
                if($LASTEXITCODE){throw 'Arbor transaction setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($x.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Arbor transaction setup/build readback failed'}
            }
        }
    }
    $id="arbor-transaction-full-$short-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
        --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P8-arbor-foundations-v2.json" `
        --data-root $data --output "$data\NativeChecks\$id" --archive-id $archive --expected-root-commit $RootCommit `
        --partition all --wall-seconds 3600 --memory-bytes 4294967296
    $nativeExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$data\NativeChecks\$id\result.json")){throw 'Arbor transaction native terminal record missing'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$id" --role native --seal-id $id
    if($LASTEXITCODE){throw 'Arbor transaction native sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE -or $nativeExit){throw 'Arbor transaction native gate failed; preserve original attempt'}
    $verdict=Get-Content -LiteralPath "$data\NativeChecks\$id\result.json" -Raw|ConvertFrom-Json
    if($verdict.complete -ne $true -or $verdict.native_checks_passed -ne $true -or $verdict.expected_cases -ne 91 -or $verdict.selected_test_id){throw 'Complete 91-case native execution required'}
    # Native execution alone does not accept P8. Independent raw-trace analysis,
    # M=4 regression, attachment and shared-edit rollback remain explicit work.
} finally {if($lock){$lock.Dispose()}}
