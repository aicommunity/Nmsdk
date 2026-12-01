[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$ctl\archive-lineage-runtime-02";$short=$RootCommit.Substring(0,8)
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$branch='work/axone_timelearner/92-evaluation-lineage-recovery'
$initializer="$ctl\Initialize-Server15-managed-v3.ps1"
$seal="$ctl\Seal-Server15Attempt-json-evaluation-v3-01.py"
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$setup="$data\Setup\prepare-$short-01"
$evidence="$data\Builds\build-$short-01";$id="archive-lineage-journal-full-$short-01"
if(Test-Path -LiteralPath $output){throw 'Fresh controller directory required'}
$null=New-Item -ItemType Directory -Path $output
$state=@{kind='axone_archive_lineage_journal_validation';schema_version=1;root_commit=$RootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');finished=$false;complete=$false;
    build_complete=$false;engineering_checks_complete=$false;scientific_evaluation_started=$false;
    new_scientific_training=$false;engineering_fixture_training=$true}
function Save-State {$state|ConvertTo-Json -Depth 10|Set-Content -LiteralPath "$output\state.tmp.json" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp.json" -Destination "$output\state.json" -Force}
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
    $probe=Get-Content -LiteralPath "$ctl\archive-lineage-probe-03\result.json" -Raw|ConvertFrom-Json
    if($probe.analysis_complete -ne $true -or $probe.checks_passed -ne 18 -or $probe.models_executed -ne $false){throw 'Actual Qt policy probe required'}
    $previous=Get-Content -LiteralPath "$ctl\json-evaluation-v3-matrix-control-01\state.json" -Raw|ConvertFrom-Json
    if($previous.finished -ne $true -or $previous.complete -ne $false){throw 'Closed negative predecessor required'}
    if((Get-FileHash -LiteralPath $seal).Hash -ne 'F72695C4F2831C0808276BCAD7F1C7D7DBE66B6A3AE9B06E80683C5A85DD4E8C' -or
       (Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Qualified helper changed'}
    $lock=[IO.File]::Open("$ctl\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon model or build is active'}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before building'}
    foreach($path in @($sdk,$build,$runtime,$setup,$evidence,"$data\NativeChecks\$id")){
        if(Test-Path -LiteralPath $path){throw 'Fresh SDK and attempt namespaces required'}
    }
    try {
        Phase 'initializing_sdk'
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' -RootBranch $branch -ModuleWorkBranch $branch
        if($LASTEXITCODE){throw 'SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        $protocol="$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-archive-lineage-journal-admission-v1.json"
        if((Get-FileHash -LiteralPath $protocol).Hash.ToLowerInvariant() -ne $probe.generated_protocol.sha256){throw 'Published protocol differs from generated exact source contract'}
        Phase 'building_sdk'
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $evidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',
                               'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj')
        if($LASTEXITCODE){throw 'SDK build failed'}
        $state.build_complete=$true;Save-State
    } finally {
        Seal-Terminal $setup 'setup' "prepare-$short-01" 'initialization.json'
        Seal-Terminal $evidence 'build' "build-$short-01" 'build-result.json'
    }
    Phase 'actual_trace_and_lineage_engineering_checks'
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py" --source-root $sdk --runtime $runtime `
        --cache "$build\CMakeCache.txt" --protocol $protocol --data-root $data --output "$data\NativeChecks\$id" `
        --archive-id $archive --expected-root-commit $RootCommit --partition all --wall-seconds 900 --memory-bytes 1073741824
    $code=$LASTEXITCODE;Seal-Terminal "$data\NativeChecks\$id" 'native' $id 'result.json'
    if($code){throw 'Engineering checks failed; no automatic retry'}
    $state.engineering_checks_complete=$true;$state.complete=$true;Phase 'engineering_checks_complete'
} catch {$state.error=$_.Exception.Message;Write-Output ($_|Out-String)}
finally {if($lock){$lock.Dispose()};$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
