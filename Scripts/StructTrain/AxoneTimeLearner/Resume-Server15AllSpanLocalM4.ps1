[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$PlanPath,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PlanSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$sdk='C:\Projects\nmsdk-axone-sdks\0a8795fa';$build='C:\Projects\nmsdk-axone-builds\0a8795fa-release-01'
$runtime="$data\Runtime\0a8795fa-release-01";$scripts="$sdk\Scripts\StructTrain\AxoneTimeLearner"
$seal="$control\Seal-Server15Attempt-arbor-attachment-v1.py";$sealSha='b5f41a387b843851b4a144f7861f35f39b8ac2460c026cc10b1d85348a4a4130'
$reader="$control\Analyze-Server15LocalM4Study-history-cache-v1.py";$helper="$scripts\Analyze-Server15NativeProbeCost.py"
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0';$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
if((Get-FileHash -LiteralPath $PlanPath).Hash -ne $PlanSha256 -or (Get-FileHash -LiteralPath $seal).Hash -ne $sealSha){throw 'Continuation plan or archive adapter changed'}
$configuration=Get-Content -LiteralPath $PlanPath -Raw|ConvertFrom-Json
if($configuration.kind -ne 'axone_all_spans_local_m4_continuation_plan' -or $configuration.schema_version -ne 1 -or
    $configuration.training_source_commit -ne '0a8795faaffcb0b01921334ae2c899b70ce8da05' -or
    $configuration.reader_source_commit -ne 'ebe73005a0da134be5e1e5810caa726bce8381b3' -or
    $configuration.reader_sha256 -ne '68a79e3c4e9b663116e5083c3cf91b249089f387d790e29ec6e28296a8aa279c' -or
    [string]::Join(',',$configuration.remaining_spans_ms) -ne '50,100,200,480' -or $configuration.repeat_completed_models -ne $false -or
    $configuration.new_dendritic_training -ne $false){throw 'Exact remaining four-span continuation required'}
if((Get-FileHash -LiteralPath $reader).Hash.ToLowerInvariant() -ne $configuration.reader_sha256){throw 'Registered corrected reader changed'}
function Verify-Pointer([string]$Id){
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$Id\pointer.archive.json"
    if($LASTEXITCODE){throw "Required immutable archive did not verify: $Id"}
}
Verify-Pointer $configuration.completed_native_id
Verify-Pointer $configuration.accepted_analysis_required
$firstFolder="$data\Experiments\$($configuration.accepted_analysis_required)"
$first=Get-Content -LiteralPath "$firstFolder\result.json" -Raw|ConvertFrom-Json
if($first.kind -ne 'axone_all_spans_local_m4_training_analysis' -or $first.analysis_complete -ne $true -or $first.span_ms -ne 25 -or
    $first.native_cases -ne 11 -or $first.conditions.Count -ne 10 -or $first.calibration_and_test_executed -ne $false -or
    $first.reader_source_commit -ne $configuration.reader_source_commit -or $first.producer_sha256 -ne $configuration.reader_sha256 -or
    (Get-FileHash -LiteralPath "$firstFolder\analysis-producer.py").Hash.ToLowerInvariant() -ne $configuration.reader_sha256){throw 'Corrected full 25-ms audit not accepted'}
Verify-Pointer $configuration.cold_analysis_id
$coldPointer="$data\Seals\$($configuration.cold_analysis_id)\pointer.archive.json"
$analysisPointers=@("$data\Seals\$($configuration.accepted_analysis_required)\pointer.archive.json")
$helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant();$locks=@()
try{
    foreach($name in @('local-evaluation-admission-worker.lock','all-span-local-worker.lock')){
        $locks+=[IO.File]::Open("$control\$name",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'"|
        Where-Object {$_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Own engineering build or native model is still active; no continuation started'}
    foreach($span in $configuration.remaining_spans_ms){
        $id="p5-local-span$span-full-0a8795fa-01";$analysisId="$id-analysis-01";$output="$data\Experiments\$analysisId"
        if((Test-Path -LiteralPath "$data\NativeChecks\$id") -or (Test-Path -LiteralPath $output)){
            throw "Existing remaining-span attempt requires explicit audit, never an automatic model retry: $id"}
        & $python -I -S -B "$scripts\run_all_span_local_gate.py" --source-root $sdk --runtime $runtime --cache "$build\CMakeCache.txt" `
            --data-root $data --protocol "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P5-all-spans-local-m4-training-span$span-v1.json" `
            --root-commit $configuration.training_source_commit --attempt-id $id
        if($LASTEXITCODE){throw "Remaining-span native execution failed; preserve without retry: $id"}
        & $python -I -S -B $reader --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
            --canonical-pointer "$data\Seals\canonical-pilot-full-379222ec-01\pointer.archive.json" --cold-pointer $coldPointer `
            --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha `
            --output $output --all-spans --temporary-projections --reader-source-commit $configuration.reader_source_commit
        $auditExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Remaining-span analysis has no terminal record'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        Copy-Item -LiteralPath $PlanPath -Destination "$output\continuation-plan.json"
        @{kind='axone_p5_history_reader_registration';schema_version=1;reader_source_commit=$configuration.reader_source_commit;
            reader_sha256=$configuration.reader_sha256;native_source_commit=$configuration.training_source_commit;
            native_pointer_sha256=(Get-FileHash -LiteralPath "$data\Seals\$id\pointer.archive.json").Hash.ToLowerInvariant();
            model_reexecuted=$false;continuation_plan_sha256=$PlanSha256.ToLowerInvariant();
            source_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
            ConvertTo-Json -Depth 7|Set-Content -LiteralPath "$output\reader-registration.json" -Encoding UTF8
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $analysisId
        if($LASTEXITCODE){throw 'Remaining-span analysis sealing failed'}
        Verify-Pointer $analysisId
        if($auditExit){throw 'Remaining-span independent audit failed; native primary data retained'}
        $analysisPointers+="$data\Seals\$analysisId\pointer.archive.json"
    }
    $summaryId=$configuration.summary_id;$output="$data\Experiments\$summaryId"
    & $python -I -S -B "$scripts\Analyze-Server15AllSpanLocalM4.py" --data-root $data --archive-id $archive `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --cold-pointer $coldPointer --output $output --training-pointers $analysisPointers
    $summaryExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$output\result.json")){throw 'All-span summary has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    Copy-Item -LiteralPath $PlanPath -Destination "$output\continuation-plan.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $summaryId
    if($LASTEXITCODE){throw 'All-span summary sealing failed'}
    Verify-Pointer $summaryId
    if($summaryExit){throw 'Joined all-span audit failed; no model replayed'}
}finally{foreach($lock in $locks){$lock.Dispose()}}
