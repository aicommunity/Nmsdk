[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidateSet(25,50,100,200,480)][int]$Span,
    [Parameter(Mandatory=$true)][string]$AnalysisId,
    [Parameter(Mandatory=$true)][string]$OutputPath
)
# A metadata projection of an existing independent audit, not a new reader.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$nativeId="p5-local-span$Span-full-0a8795fa-01"
if($AnalysisId -notmatch ('^'+[regex]::Escape($nativeId)+'-analysis-[0-9]{2}$')){throw 'Wrong span analysis ID'}
$target=[IO.Path]::GetFullPath($OutputPath)
if(!$target.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $target)){
    throw 'Fresh control-directory summary required'
}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$sealer="$control\Seal-Server15TrainedArborAdmission-v1.py"
if((Get-FileHash -LiteralPath $sealer).Hash -ne '08C4CF04D0129454CDC073E93280FFC4DADAEA8279B4B80A8788430B7C37D2B0'){
    throw 'Published archive adapter changed'
}
foreach($id in @($nativeId,$AnalysisId)){
    & $python -I -S -B $sealer --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
        --verify-pointer "$data\Seals\$id\pointer.archive.json" --maximum-bytes 68719476736 --maximum-files 1000000
    if($LASTEXITCODE){throw 'Independent/native archive readback failed'}
}
function File-Record([string]$Path){
    @{path=$Path;bytes=(Get-Item -LiteralPath $Path).Length;sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()}
}
$resultPath="$data\Experiments\$AnalysisId\result.json"
$d=Get-Content -LiteralPath $resultPath -Raw|ConvertFrom-Json
$analysisPointer="$data\Seals\$AnalysisId\pointer.archive.json";$nativePointer="$data\Seals\$nativeId\pointer.archive.json"
$ap=Get-Content -LiteralPath $analysisPointer -Raw|ConvertFrom-Json
$np=Get-Content -LiteralPath $nativePointer -Raw|ConvertFrom-Json
if($d.kind -ne 'axone_all_spans_local_m4_training_analysis' -or $d.analysis_complete -ne $true -or
   $d.calibration_and_test_executed -ne $false -or $d.span_ms -ne $Span -or $d.native_cases -ne 11 -or $d.conditions.Count -ne 10 -or
   $d.native_manifest_sha256 -ne $np.manifest.sha256 -or $d.native_pointer_sha256 -ne (File-Record $nativePointer).sha256 -or
   $d.mutation_checks.Count -ne 6 -or @($d.mutation_checks|Where-Object {$_.rejected -ne $true}).Count){throw 'Independent summary scope changed'}
$summary=[ordered]@{kind="axone_p5_span$($Span)_independent_summary";schema_version=1;observed_utc=[DateTime]::UtcNow.ToString('o');
    projection_role='compact metadata from an existing independent audit; no new model or reader run';
    analysis_id=$AnalysisId;analysis_manifest_sha256=$ap.manifest.sha256;integrity_readback_verified=$true;
    analysis_result=(File-Record $resultPath);analysis_pointer=(File-Record $analysisPointer);native_pointer=(File-Record $nativePointer);
    projection_producer=(File-Record $PSCommandPath)}
foreach($field in @('analysis_complete','native_cases','span_ms','actual_training_windows','actual_training_samples','classification_evaluated',
    'calibration_and_test_executed','producer_sha256','reader_source_commit','native_manifest_sha256','native_pointer_sha256',
    'cold_analysis_pointer_sha256','history_cache_semantics','mutation_checks','graph_import_replay_complete','source_closure')){
    $summary[$field]=$d.$field
}
$summary.conditions=@($d.conditions|Select-Object id,method,role,plasticity_enabled,initial_state_id,presentations,state,exact,initial_ticks,final_ticks)
$raw=[Text.UTF8Encoding]::new($false).GetBytes(($summary|ConvertTo-Json -Depth 24)+"`n")
if($raw.Length -gt 1MB){throw 'Compact publication size exceeded'}
$file=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try{$file.Write($raw,0,$raw.Length);$file.Flush($true)}finally{$file.Dispose()}
@{summary=$target;bytes=$raw.Length;analysis_manifest_sha256=$ap.manifest.sha256}|ConvertTo-Json -Compress
