[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [switch]$ValidateOnly
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$env:PATH=(Split-Path -Parent $git)+';C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$source='C:\Projects\nmsdk-axone-timelearner';$branch='work/axone_timelearner/30-followup-admission'
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)){
    throw 'A new control output namespace is required'
}
New-Item -ItemType Directory -Path $output | Out-Null
$state=[ordered]@{kind='main_followup_admission_execution';schema_version=1;root_commit=$RootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');finished=$false;complete=$false;
    status='validating';validation_only=$ValidateOnly.IsPresent;validation_complete=$false;
    native_controller_started=$false;model_training_allowed=$false;native_stages=@();
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
function Save-State {
    [IO.File]::WriteAllText("$output\state.json",($script:state | ConvertTo-Json -Depth 14),[Text.UTF8Encoding]::new($false))
}
function Assert-Data {
    $volume=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    $marker=Get-Content -LiteralPath "$data\archive.root.json" -Raw | ConvertFrom-Json
    if($volume.FileSystem -ne 'NTFS' -or $volume.VolumeSerialNumber -ne 'CC129017' -or
       $marker.archive_id -ne $archive -or $marker.volume_serial -ne $volume.VolumeSerialNumber -or
       $marker.authoritative_root -ne $data){throw 'Declared data root or volume changed'}
}
function Assert-NoNative {
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon native/build process is active'}
}
function Assert-Native([string]$id) {
    & $python -I -S -B $script:seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw "Native readback failed: $id"}
    $pointer=Get-Content -LiteralPath "$data\Seals\$id\pointer.archive.json" -Raw | ConvertFrom-Json
    $s=$pointer.status
    if($pointer.attempt_relative -ne "NativeChecks/$id" -or $s.role -ne 'native' -or $s.complete -ne $true -or
       $s.validity -ne 'valid' -or $s.native_checks_passed -ne $true -or $s.process_closure -ne 'bound_windows_job_closed' -or
       $s.process_evidence.runtime_provenance -ne 'loaded_files_captured' -or
       $s.process_evidence.cooperative_capture -ne 'completed'){throw "Native evidence failed: $id"}
    $r=Get-Content -LiteralPath "$data\NativeChecks\$id\result.json" -Raw | ConvertFrom-Json
    $count=9;if($id -match '-smoke-'){$count=1}
    if($r.expected_cases -ne $count -or $r.native_checks_passed -ne $true){throw "Unexpected declaration count: $id"}
    $script:state.native_stages+=@{id=$id;expected_cases=$count;passed=$true};Save-State
}
try {
    Assert-Data
    $native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-profile-v8.py"
    if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
    if((Get-FileHash -LiteralPath $seal).Hash -ne 'C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'){throw 'Archive adapter changed'}
    $bin=((& $git -C $source ls-tree $RootCommit Bin) -split '\s+')[2]
    if($LASTEXITCODE -or $bin -notmatch '^[0-9a-f]{40}$'){throw 'Root commit unavailable'}
    foreach($entry in @(@{file='P4-main-dendritic-training-admission-v2.json';prefix='P4DendriticPlan.';kind='dendritic_main_training_admission_contract'},
                       @{file='P6-main-axone-evaluation-admission-v4.json';prefix='P6MainPlan.';kind='axone_main_evaluation_admission_v3_contract'})){
        $text=& $git -C "$source\Bin" show "${bin}:Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/$($entry.file)"
        if($LASTEXITCODE){throw 'Committed followup protocol unavailable'}
        $recipe=($text -join "`n") | ConvertFrom-Json
        if($recipe.kind -ne $entry.kind -or $recipe.runtime_execution_allowed -ne $true -or
           $recipe.model_calculate_called_by_tests -ne $false -or @($recipe.expected_test_ids).Count -ne 9 -or
           @($recipe.expected_test_ids | Select-Object -Unique).Count -ne 9 -or
           @($recipe.expected_test_ids | Where-Object {!$_.StartsWith($entry.prefix)}).Count){throw 'Declaration-only protocol changed'}
    }
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1";Save-State
    if($ValidateOnly){$state.validation_complete=$true;$state.status='validated_without_execution';return}
    $state.status='waiting_for_main_axone_admission';Save-State
    $predecessor="$control\main-axone-admission-sequence-02\state.json";$deadline=[DateTime]::UtcNow.AddHours(18)
    while($true){
        Assert-Data;$prior=$null
        try{$prior=Get-Content -LiteralPath $predecessor -Raw | ConvertFrom-Json}catch{}
        if($prior -and $prior.finished -eq $true){break}
        if($prior -and $prior.process_id -and !(Get-CimInstance Win32_Process -Filter "ProcessId=$($prior.process_id)")){
            throw 'Predecessor handle missing without terminal state; do not retry native work'
        }
        if([DateTime]::UtcNow -ge $deadline){throw 'Eighteen-hour predecessor wait expired'}
        Start-Sleep -Seconds 30
    }
    $state.predecessor_terminal_status=$prior.status;Save-State
    if($prior.complete -ne $true){throw 'Main axone admission predecessor failed'}
    Assert-NoNative
    if(!$prior.native_gate_id -or $prior.native_gate_id -notmatch '^main-axone-admission-full-[0-9a-f]{8}-01$'){
        throw 'Unexpected predecessor native identity'
    }
    Assert-Native $prior.native_gate_id
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the admission build'}
    $state.status='building_and_running_dendritic_admission';$state.native_controller_started=$true;Save-State
    & $native -RootCommit $RootCommit -StudyId 'main-dendritic-admission' -ProtocolFile 'P4-main-dendritic-training-admission-v2.json' `
        -SmokeCase 'P4DendriticPlan.AdmitsCanonicalClassic' `
        -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_CompositeTraining.cpp.obj',
                           'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj') `
        -WallSeconds 900 -MemoryBytes 2147483648 `
        -PrerequisiteAnalysisId 'dendritic-policy-full-8bc08af9-01-analysis-01' `
        -PrerequisiteNativeGateId $prior.native_gate_id -RootBranch $branch -ModuleWorkBranch $branch `
        -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
    if(!$?){throw 'Dendritic declaration controller failed'}
    $short=$RootCommit.Substring(0,8)
    foreach($scope in @('smoke','full')){Assert-Native "main-dendritic-admission-$scope-$short-01"}
    Assert-NoNative;$state.status='running_main_evaluation_admission';Save-State
    $sdk="C:\Projects\nmsdk-axone-sdks\$short";$runtime="$data\Runtime\$short-release-01"
    foreach($scope in @('smoke','full')){
        Assert-Data;Assert-NoNative;$id="main-axone-evaluation-admission-$scope-$short-01"
        $arguments=@('-I','-S','-B',"$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py",'--source-root',$sdk,
            '--runtime',$runtime,'--cache',"C:\Projects\nmsdk-axone-builds\$short-release-01\CMakeCache.txt",'--protocol',
            "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-main-axone-evaluation-admission-v4.json",
            '--data-root',$data,'--output',"$data\NativeChecks\$id",'--archive-id',$archive,'--expected-root-commit',$RootCommit,
            '--partition','all','--wall-seconds','900','--memory-bytes','2147483648')
        if($scope -eq 'smoke'){$arguments+=@('--case-id','P6MainPlan.RejectsUnboundSource')}
        & $python @arguments;$passed=($LASTEXITCODE -eq 0)
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\NativeChecks\$id" --role native --seal-id $id
        if($LASTEXITCODE){throw "Sealing failed: $id"}
        Assert-Native $id
        if(!$passed){throw "Preserved native failure: $id"}
    }
    $state.complete=$true;$state.status='both_declaration_groups_passed_no_models_executed'
} catch {
    $state.error=$_.Exception.Message;$state.status='stopped_without_retry'
} finally {
    $state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
}
if(!$state.complete){exit 1}
