Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
function Read-Receipt([string]$path){
    $stream=[IO.File]::Open($path,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$memory=New-Object IO.MemoryStream
    try{$stream.CopyTo($memory);$raw=$memory.ToArray()}finally{$stream.Dispose();$memory.Dispose()}
    $hash=[Security.Cryptography.SHA256]::Create()
    try{$sha=[BitConverter]::ToString($hash.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}finally{$hash.Dispose()}
    [pscustomobject]@{raw=$raw;value=([Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json);record=@{path=$path;bytes=$raw.Length;sha256=$sha}}
}
$q=Read-Receipt ($ctl+'\peer-main-queue250-authority-n15-01\result.json')
$f=Read-Receipt ($ctl+'\peer-main-queue250-g02-finalizer-01\result.json')
$source=Read-Receipt ($ctl+'\cohort-foundations258-source-qualification-02\result.json')
if(-not $f.value.finished -or -not $f.value.complete -or @($f.value.cases|Where-Object reader_complete).Count -ne 10){throw 'g02_not_fully_read'}
if(@($q.value.groups|Where-Object {$_.group_ordinal -eq 2 -and $_.phase -eq 'complete'}).Count -ne 1){throw 'g02_not_adopted'}
if(-not $source.value.finished -or -not $source.value.complete -or $source.value.checks.tests_run -ne 13){throw 'source02_not_accepted'}
$output=Join-Path $ctl 'cohort-foundations258-readback-01'
if(Test-Path -LiteralPath $output){throw 'fresh_readback_required'}
New-Item -ItemType Directory -Path $output|Out-Null
$inputs=@(
    @('cohort-foundations258-source-qualification-01\result.json','cohort-native258-source-refusal-01.json'),
    @('cohort-foundations258-source-qualification-02\result.json','cohort-native258-source-acceptance-02.json'),
    @('cohort-foundations258-source-01\source.json','cohort-native258-source-manifest-01.json'),
    @('cohort-foundations258-source-02\source.json','cohort-native258-source-manifest-03.json'),
    @('cohort-foundations258-native-source-01\source.json','cohort-native258-native-source-manifest-01.json'),
    @('cohort-foundations258-native-source-01\preflight.json','cohort-native258-native-preflight-01.json'),
    @('cohort-foundations258-native-owner-01\result.json','cohort-native258-native-launch-01.json'),
    @('combined-sdk255-build-owner-01\result.json','p7-sdk255-build-progress-03.json'),
    @('combined-sdk255-build-owner-01\build-controller\result.json','p7-sdk255-controller-progress-03.json')
)
$records=@(foreach($row in $inputs){
    $r=Read-Receipt (Join-Path $ctl $row[0]);if($r.raw.Length -gt 1MB){throw 'receipt_file_budget'}
    [IO.File]::WriteAllBytes((Join-Path $output $row[1]),$r.raw)
    [ordered]@{name=$row[1];source_record=$r.record}
})
foreach($attempt in @('01','02')){
    $review='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\cohort-foundations258-source-checks-'+$attempt
    foreach($entry in @(@('checks.json','checks'),@('result.json','owned-job'))){
        $r=Read-Receipt (Join-Path $review $entry[0]);$name='cohort-native258-source-'+$entry[1]+'-'+$attempt+'.json'
        [IO.File]::WriteAllBytes((Join-Path $output $name),$r.raw);$records+= [ordered]@{name=$name;source_record=$r.record}
    }
}
Copy-Item -LiteralPath 'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\cohort-foundations258-source-checks-01\stderr.log' -Destination (Join-Path $output 'cohort-native258-source-refusal-details-01.txt')
[IO.File]::WriteAllBytes((Join-Path $output 'queue-pipeline250-followup-03.json'),$q.raw)
[IO.File]::WriteAllBytes((Join-Path $output 'queue-pipeline250-g02-finalizer-complete-01.json'),$f.raw)
$counts=[ordered]@{}
foreach($key in @('TP','FP','FN','TN')){$sum=0L;foreach($case in $f.value.cases){$sum+=[long]$case.independent_counts.$key};$counts[$key]=$sum}
$numeric=[ordered]@{kind='axone_g02_completed_numeric_readback';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
    models_executed_by_snapshot=$false;training_repeated=$false;Native_repeated=$false;g02_complete=$true;reader_cases=10;
    windows=[long](($f.value.cases|Measure-Object actual_windows -Sum).Sum);samples=[long](($f.value.cases|Measure-Object actual_samples -Sum).Sum);
    classifiers_accepted_before_Test=@($f.value.cases|Where-Object classifier_accepted_before_test).Count;independent_counts=$counts;
    numeric_completeness_does_not_imply_classifier_acceptance=$true;queue_record=$q.record;finalizer_record=$f.record}
[IO.File]::WriteAllText((Join-Path $output 'queue-pipeline250-g02-complete-readback-01.json'),($numeric|ConvertTo-Json -Depth 7)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$processes=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'"|Where-Object {$_.CommandLine -like '*run-first-cohort153258.py*'}|Select-Object ProcessId,ParentProcessId,CreationDate,ExecutablePath,CommandLine)
$state=[ordered]@{kind='axone_cohort153_source_and_launch_readback';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
    models_executed_by_snapshot=$false;source02_accepted=$true;source_tests=13;full153_Native_not_attested_by_snapshot=$true;
    records=$records;native_controller_processes=$processes;g02_numeric_readback=$numeric}
[IO.File]::WriteAllText((Join-Path $output 'cohort-native258-readback-01.json'),($state|ConvertTo-Json -Depth 9)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{source_tests=13;g02_windows=$numeric.windows;g02_samples=$numeric.samples;classifiers_accepted=$numeric.classifiers_accepted_before_Test;counts=$counts;native_controller_processes=$processes.Count}|ConvertTo-Json -Depth 4 -Compress
