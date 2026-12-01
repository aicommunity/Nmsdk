[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output="$control\native-group-ten-control-02";$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$rootCommit='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1';$sdk='C:\Projects\nmsdk-axone-sdks\039cc70e'
$build='C:\Projects\nmsdk-axone-builds\039cc70e-release-01';$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$qualifiedSource=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $qualifiedSource) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.models_executed -ne $false -or $preparation.unit_tests -ne 17){throw 'Qualified capsule source required'}
foreach($record in $preparation.source_records){
    $path=Join-Path $qualifiedSource $record.workspace_path
    if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Qualified runtime recovery producer changed'}
}
$helper=Join-Path $PSScriptRoot 'runtime_execution_capsule.py'
$policy=Join-Path $qualifiedSource 'Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\execution\runtime-capsule-v1.json'
$seal="$sdk\Scripts\StructTrain\AxoneTimeLearner\Seal-Server15Attempt.py";$sealSha=(Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant()
$execution="$data\Experiments\native-group-control-039cc70e-execution-02"
$analysis="$data\Experiments\native-group-control-039cc70e-analysis-01"
$runtime="$data\Runtime\039cc70e-execution-01";$capsule="$data\Experiments\runtime-capsule-039cc70e-01\capsule.json"
$state=@{kind='axone_native_group_control_sequence';schema_version=2;root_commit=$rootCommit;
    controller_source_commit=$ControllerSourceCommit;process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');
    finished=$false;complete=$false;native_controls_complete=$false;independent_physical_parity_accepted=$false;
    scientific_matrix_complete=$false;existing_build_reused=$true}
function Save-State {
    $state|ConvertTo-Json -Depth 10|Set-Content -LiteralPath "$output\state.tmp.json" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp.json" -Destination "$output\state.json" -Force
}
function Set-Phase([string]$Phase){
    @{phase=$Phase;root_commit=$rootCommit;controller_source_commit=$ControllerSourceCommit;observed_utc=[DateTime]::UtcNow.ToString('o')}|
        ConvertTo-Json|Set-Content -LiteralPath "$output\progress.json" -Encoding UTF8
}
function Seal-Terminal([string]$Path,[string]$Id){
    if(Test-Path -LiteralPath "$Path\result.json"){
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $Path --role analysis --seal-id $Id
        if($LASTEXITCODE){throw "Runtime recovery sealing failed: $Id"}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
        if($LASTEXITCODE){throw "Runtime recovery archive readback failed: $Id"}
    }
}
$lock=$null;Save-State
try {
    $env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
    $env:GIT_OPTIONAL_LOCKS='0';$env:GIT_TERMINAL_PROMPT='0';$env:GCM_INTERACTIVE='Never'
    $prior=Get-Content -LiteralPath "$control\native-group-ten-control-01\state.json" -Raw|ConvertFrom-Json
    $owner=Get-Content -LiteralPath "$control\native-group-ten-control-01\launch.json" -Raw|ConvertFrom-Json
    if($prior.finished -ne $true -or $prior.complete -ne $false -or $prior.root_commit -ne $rootCommit -or
       $prior.process_id -ne 4064 -or $owner.process_id -ne 4064 -or
       $owner.process_creation_utc -ne '2026-12-01T10:48:19.4997040Z'){throw 'Original terminal owner not established'}
    $oldProcess=Get-CimInstance Win32_Process -Filter 'ProcessId=4064'
    if($oldProcess -and $oldProcess.CreationDate.ToUniversalTime().ToString('o') -eq $owner.process_creation_utc){throw 'Original owner is still live'}
    $failure=Get-Content -LiteralPath "$data\Experiments\native-group-control-039cc70e-execution-01\result.json" -Raw|ConvertFrom-Json
    if($failure.analysis_complete -ne $false -or @($failure.cases.PSObject.Properties).Count -ne 0 -or
       $failure.error -notmatch 'native_control_aggregate_disk_preflight'){throw 'Only the known pre-model failure may be resumed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\native-group-control-039cc70e-execution-01\pointer.archive.json"
    if($LASTEXITCODE){throw 'Original rejected attempt changed'}
    $lock=[IO.File]::Open("$control\local-evaluation-admission-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon build or model is active'}
    foreach($suffix in @('s0','p0','p1','p2','p3','p4','p5','p6','p7','p8','p9')){
        $id="ngc-039cc70e-$suffix-01"
        foreach($path in @("$data\NativeChecks\$id","$data\Seals\$id","$data\Runtime\ngc-039cc70e-$suffix","$data\Reservations\MainDisk\$id.json")){
            if(Test-Path -LiteralPath $path){throw 'A primary control already exists; no numerical retry permitted'}
        }
    }
    foreach($path in @($execution,$analysis,$runtime,$capsule,"$data\Seals\native-group-control-039cc70e-execution-02","$data\Seals\native-group-control-039cc70e-analysis-01")){
        if(Test-Path -LiteralPath $path){throw 'Fresh recovery and first genuine analysis namespaces required'}
    }
    Set-Phase 'preparing_execution_capsule'
    & $python -I -S -B $helper create --data-root $data --source-runtime "$data\Runtime\039cc70e-release-01" `
        --execution-runtime $runtime --policy $policy --copies 11 --evidence $capsule
    if($LASTEXITCODE){throw 'Execution runtime creation failed'}
    & $python -I -S -B $helper verify --data-root $data --evidence $capsule
    if($LASTEXITCODE){throw 'Execution runtime did not verify'}
    $state.runtime_capsule_path=$capsule;$state.runtime_capsule_sha256=(Get-FileHash -LiteralPath $capsule).Hash.ToLowerInvariant();Save-State
    Set-Phase 'serial_and_ten_parallel_controls'
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGroupControl.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --root-commit $rootCommit --data-root $data `
        --output $execution --plan-workspace-path 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-ten-control-v1/plan.json'
    $executionExit=$LASTEXITCODE
    if(Test-Path -LiteralPath "$execution\result.json"){
        Copy-Item -LiteralPath $capsule -Destination "$execution\execution-capsule.json"
        Copy-Item -LiteralPath $PSCommandPath -Destination "$execution\recovery-producer.ps1"
        Seal-Terminal $execution 'native-group-control-039cc70e-execution-02'
    }
    if($executionExit){throw 'Recovered control execution failed; preserve every case'}
    Set-Phase 'independent_physical_parity_audit'
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeGroupControl.py" `
        --data-root $data --execution-pointer "$data\Seals\native-group-control-039cc70e-execution-02\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --output $analysis
    $analysisExit=$LASTEXITCODE;Seal-Terminal $analysis 'native-group-control-039cc70e-analysis-01'
    if($analysisExit){throw 'Recovered control independent audit failed'}
    $proof=Get-Content -LiteralPath "$analysis\result.json" -Raw|ConvertFrom-Json
    if($proof.analysis_complete -ne $true -or $proof.maximum_verified_workers -ne 10 -or $proof.actual_native_cases -ne 11 -or
       $proof.windows -ne 99 -or $proof.ten_native_processes_overlapped -ne $true -or
       $proof.all_parallel_physical_traces_equal_serial_and_legacy -ne $true){throw 'Incomplete actual ten-worker evidence'}
    & $python -I -S -B $helper verify --data-root $data --evidence $capsule
    if($LASTEXITCODE){throw 'Parent or execution runtime changed during controls'}
    $state.complete=$true;$state.native_controls_complete=$true;$state.independent_physical_parity_accepted=$true
    Set-Phase 'completed_m4_control_parity'
} catch {$state.error=$_.Exception.Message;Write-Output ($_|Out-String)}
finally {if($lock){$lock.Dispose()};$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
