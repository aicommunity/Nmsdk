Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
function Read-Receipt([string]$path){
    for($attempt=0;$attempt -lt 20;$attempt++){
        $stream=[IO.File]::Open($path,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        $memory=New-Object IO.MemoryStream
        try{$stream.CopyTo($memory);$raw=$memory.ToArray()}finally{$stream.Dispose();$memory.Dispose()}
        try{$value=[Text.Encoding]::UTF8.GetString($raw).TrimStart([char]0xFEFF)|ConvertFrom-Json;break}catch{if($attempt -eq 19){throw ($path+': '+$_.Exception.Message)};Start-Sleep -Milliseconds 100}
    }
    $hash=[Security.Cryptography.SHA256]::Create()
    try{$sha=[BitConverter]::ToString($hash.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}finally{$hash.Dispose()}
    [pscustomobject]@{raw=$raw;value=$value;record=@{path=$path;bytes=$raw.Length;sha256=$sha}}
}
$q=Read-Receipt ($ctl+'\peer-main-queue250-authority-n15-01\result.json')
$f=Read-Receipt ($ctl+'\peer-main-queue250-g03-finalizer-01\result.json')
$source=Read-Receipt ($ctl+'\cohort-foundations260-source-qualification-01\result.json')
$peers=Read-Receipt ($ctl+'\private-peers259-completed-readback-01\result.json')
if(-not $f.value.finished -or -not $f.value.complete -or @($f.value.cases|Where-Object reader_complete).Count -ne 10){throw 'g03_not_fully_read'}
if(@($q.value.groups|Where-Object {$_.group_ordinal -eq 3 -and $_.phase -eq 'complete'}).Count -ne 1){throw 'g03_not_adopted'}
if(-not $source.value.finished -or -not $source.value.complete -or $source.value.checks.tests_run -ne 16){throw 'source260_not_accepted'}
if(-not $peers.value.finished -or -not $peers.value.complete -or $peers.value.actual_translation_units_syntax_checked -ne 5){throw 'peers259_not_accepted'}
$output=Join-Path $ctl 'cohort-foundations260-readback-02'
if(Test-Path -LiteralPath $output){throw 'fresh_readback_required'}
New-Item -ItemType Directory -Path $output|Out-Null
$inputs=@(
    @(($ctl+'\cohort-foundations260-readback-01\snapshot-refusal.json'),'cohort-native260-snapshot-refusal-01.json'),
    @(($ctl+'\combined-sdk255-build-owner-01\result.json'),'p7-sdk255-build-closed-negative-01.json'),
    @(($ctl+'\combined-sdk255-build-owner-01\build-controller\result.json'),'p7-sdk255-controller-complete-01.json'),
    @(($data+'\Reviews\build-axone-admission-1d437b4b-01\result.json'),'p7-sdk255-build-owned-job-01.json'),
    @(($data+'\Builds\build-axone-admission-1d437b4b-01\build-result.json'),'p7-sdk255-build-commands-01.json'),
    @(($ctl+'\p7-build255-auxiliary-observer-01\result.json'),'p7-sdk255-auxiliary-observer-complete-01.json'),
    @(($ctl+'\cohort-foundations258-native-owner-01\result.json'),'cohort-native258-prestart-refusal-01.json'),
    @(($data+'\Reviews\cohort-foundations258-artifact-admission-01\verification.json'),'cohort-native258-artifact-refusal-01.json'),
    @(($data+'\Reviews\cohort-foundations258-artifact-admission-01\result.json'),'cohort-native258-artifact-refusal-owned-job-01.json'),
    @(($ctl+'\private-peers259-source-qualification-01\result.json'),'private-peers259-source-refusal-01.json'),
    @(($data+'\Reviews\private-peers259-syntax-01\syntax.json'),'private-peers259-syntax-refusal-01.json'),
    @(($ctl+'\private-peers259-source-01\source.json'),'private-peers259-source-manifest-01.json'),
    @(($ctl+'\private-peers259-source-02\source.json'),'private-peers259-source-manifest-02.json'),
    @(($ctl+'\private-peers259-source-qualification-02\result.json'),'private-peers259-source-auxiliary-refusal-02.json'),
    @(($data+'\Reviews\private-peers259-syntax-02\syntax.json'),'private-peers259-syntax-completed-02.json'),
    @(($data+'\Reviews\private-peers259-syntax-02\result.json'),'private-peers259-syntax-owned-job-02.json'),
    @(($ctl+'\private-peers259-completed-readback-01\result.json'),'private-peers259-completed-readback-owner-01.json'),
    @(($data+'\Reviews\private-peers259-completed-readback-01\verification.json'),'private-peers259-completed-readback-checks-01.json'),
    @(($data+'\Reviews\private-peers259-completed-readback-01\result.json'),'private-peers259-completed-readback-owned-job-01.json'),
    @(($ctl+'\private-peers259-readback-source-01\source.json'),'private-peers259-completed-readback-source-01.json'),
    @(($ctl+'\cohort-foundations260-source-01\source.json'),'cohort-native260-source-manifest-01.json'),
    @(($ctl+'\cohort-foundations260-source-qualification-01\result.json'),'cohort-native260-source-acceptance-01.json'),
    @(($data+'\Reviews\cohort-foundations260-source-checks-01\checks.json'),'cohort-native260-source-checks-01.json'),
    @(($data+'\Reviews\cohort-foundations260-source-checks-01\result.json'),'cohort-native260-source-owned-job-01.json'),
    @(($ctl+'\cohort-foundations260-native-source-01\source.json'),'cohort-native260-native-source-manifest-01.json'),
    @(($ctl+'\cohort-foundations260-native-source-01\preflight.json'),'cohort-native260-native-preflight-01.json'),
    @(($ctl+'\cohort-foundations260-native-owner-01\result.json'),'cohort-native260-native-launch-01.json'),
    @(($data+'\Reviews\cohort-foundations260-artifact-admission-01\verification.json'),'cohort-native260-artifact-acceptance-01.json'),
    @(($data+'\Reviews\cohort-foundations260-artifact-admission-01\result.json'),'cohort-native260-artifact-owned-job-01.json')
)
$records=@(foreach($row in $inputs){
    $r=Read-Receipt $row[0];if($r.raw.Length -gt 1MB){throw 'receipt_file_budget'}
    [IO.File]::WriteAllBytes((Join-Path $output $row[1]),$r.raw)
    [ordered]@{name=$row[1];source_record=$r.record}
})
Copy-Item -LiteralPath ($data+'\Reviews\private-peers259-syntax-01\syntax-4.stdout.log') -Destination (Join-Path $output 'private-peers259-source-refusal-details-01.txt')
[IO.File]::WriteAllBytes((Join-Path $output 'queue-pipeline250-followup-04.json'),$q.raw)
[IO.File]::WriteAllBytes((Join-Path $output 'queue-pipeline250-g03-finalizer-complete-01.json'),$f.raw)
$counts=[ordered]@{}
foreach($key in @('TP','FP','FN','TN')){$sum=0L;foreach($case in $f.value.cases){$sum+=[long]$case.independent_counts.$key};$counts[$key]=$sum}
$numeric=[ordered]@{kind='axone_g03_completed_numeric_readback';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
    models_executed_by_snapshot=$false;training_repeated=$false;Native_repeated=$false;g03_complete=$true;reader_cases=10;
    windows=[long](($f.value.cases|Measure-Object actual_windows -Sum).Sum);samples=[long](($f.value.cases|Measure-Object actual_samples -Sum).Sum);
    classifiers_accepted_before_Test=@($f.value.cases|Where-Object classifier_accepted_before_test).Count;independent_counts=$counts;
    numeric_completeness_does_not_imply_classifier_acceptance=$true;queue_record=$q.record;finalizer_record=$f.record}
[IO.File]::WriteAllText((Join-Path $output 'queue-pipeline250-g03-complete-readback-01.json'),($numeric|ConvertTo-Json -Depth 7)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$state=[ordered]@{kind='axone_cohort260_and_private_peers259_readback';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
    models_executed_by_snapshot=$false;source260_accepted=$true;source_tests=16;private_peer_translation_units_checked=5;
    full153_and175_Native_not_attested_by_snapshot=$true;records=$records;g03_numeric_readback=$numeric}
[IO.File]::WriteAllText((Join-Path $output 'cohort-native260-readback-02.json'),($state|ConvertTo-Json -Depth 9)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{source_tests=16;private_peer_translation_units=5;g03_windows=$numeric.windows;g03_samples=$numeric.samples;classifiers_accepted=$numeric.classifiers_accepted_before_Test;counts=$counts}|ConvertTo-Json -Depth 4 -Compress
