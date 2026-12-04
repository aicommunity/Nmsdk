[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false';$env:GIT_OPTIONAL_LOCKS='0'
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$out="$control\p4-main-matrix-$short-01";$matrix="$data\Experiments\main-group-matrix-$short-01"
$runtime="$data\Runtime\$short-execution-01";$capsule="$data\Experiments\runtime-capsule-$short-01\capsule.json"
$recovery="$data\Seals\physical-recovery-a11f0976-analysis-01\pointer.archive.json"
foreach($path in @($out,$matrix,$runtime,$capsule)){if(Test-Path -LiteralPath $path){throw "Fresh primary matrix namespace required: $path"}}
$built=Get-Content -LiteralPath "$control\p4-continuation-build-$short-01\state.json" -Raw|ConvertFrom-Json
if(!$built.finished -or !$built.complete -or !$built.full_sdk_compiled -or $built.root_commit -ne $RootCommit){throw 'Completed exact SDK build required'}
$accepted=Get-Content -LiteralPath "$control\p4-continuation-controls-5c2f63ac-02\state.json" -Raw|ConvertFrom-Json
if(!$accepted.finished -or !$accepted.complete -or !$accepted.actual_nine_cpp_checks_passed -or !$accepted.actual_one_ten_process_parity_passed){throw 'Accepted real decoder and process controls required'}
if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_p4_continuation_matrix_sequence';schema_version=1;root_commit=$RootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');finished=$false;complete=$false;
    primary_matrix_controller_started=$false;matrix_output=$matrix;phase='preparing_execution_runtime';
    new_training_conditions=250;retained_original_training_conditions=10;native_parallelism=10;reader_parallelism=1;
    recovery_analysis_pointer=$recovery;classification_evaluated=$false;error=$null;
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
function Save-State {[IO.File]::WriteAllText("$out\state.json",($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
try {
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\runtime_execution_capsule.py" create `
        --data-root $data --source-runtime "$data\Runtime\$short-release-01" --execution-runtime $runtime `
        --policy "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\execution\runtime-capsule-v1.json" --copies 10 --evidence $capsule
    if($LASTEXITCODE){throw 'Execution runtime creation failed'}
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\runtime_execution_capsule.py" verify --data-root $data --evidence $capsule
    if($LASTEXITCODE){throw 'Execution runtime verification failed'}
    $state.phase='running_remaining_primary_groups';$state.primary_matrix_controller_started=$true;Save-State
    # Native groups and readers own their bounded Windows Jobs. The complete
    # matrix has no outer seven-day cancellation that could interrupt a Train.
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\run_main_group_batch.py" `
        --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" --data-root $data `
        --root-commit $RootCommit --output $matrix --recovery-analysis-pointer $recovery
    $state.matrix_controller_exit=$LASTEXITCODE
    if($LASTEXITCODE){throw 'Primary matrix stopped; inspect exact closed/active jobs without automatic Train retry'}
    $result=Get-Content -LiteralPath "$matrix\result.json" -Raw|ConvertFrom-Json
    if(!$result.finished -or !$result.analysis_complete -or !$result.training_matrix_complete -or @($result.cases).Count -ne 260){throw 'Full audited main Train matrix not established'}
    $state.complete=$true;$state.phase='main_training_matrix_complete_p6_pending'
} catch {$state.error=$_.Exception.Message;Save-State;throw}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
