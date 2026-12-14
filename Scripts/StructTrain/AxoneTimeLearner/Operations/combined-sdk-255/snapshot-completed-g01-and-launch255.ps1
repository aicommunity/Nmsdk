$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$c='C:\Projects\nmsdk-axone-control'
function Receipt([string]$p){
 $s=[IO.File]::Open($p,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$m=New-Object IO.MemoryStream
 try{$s.CopyTo($m);$b=$m.ToArray()}finally{$s.Dispose();$m.Dispose()}
 $h=[Security.Cryptography.SHA256]::Create();try{$sha=[BitConverter]::ToString($h.ComputeHash($b)).Replace('-','').ToLowerInvariant()}finally{$h.Dispose()}
 [pscustomobject]@{value=([Text.Encoding]::UTF8.GetString($b)|ConvertFrom-Json);record=@{path=$p;bytes=$b.Length;sha256=$sha}}
}
$dir=Join-Path $c 'queue-pipeline250-g01-complete-readback-01';if(Test-Path -LiteralPath $dir){throw 'g01 readback exists'};New-Item -ItemType Directory -Path $dir|Out-Null
$q=Receipt "$c\peer-main-queue250-authority-n15-01\result.json";$f=Receipt "$c\reader-cli249-g01-finalizer-02\result.json";$o=Receipt "$c\reader-cli249-g01-owner-01\result.json"
$row=@($q.value.groups|Where-Object group_ordinal -eq 1)[0]
if($row.phase -ne 'complete' -or -not $f.value.complete -or -not $o.value.complete -or @($f.value.cases|Where-Object reader_complete).Count -ne 10){throw 'g01 not completely read'}
$counts=[ordered]@{};foreach($key in @('TP','FP','FN','TN')){$sum=0L;foreach($x in $f.value.cases){$sum+=[long]$x.independent_counts.$key};$counts[$key]=$sum}
$v=[ordered]@{kind='axone_g01_completed_numeric_readback';time_utc=(Get-Date).ToUniversalTime().ToString('o');models_executed_by_snapshot=$false;training_repeated=$false;Native_repeated=$false;queue_complete=$q.value.complete;queue_groups=@($q.value.groups|Select-Object group_ordinal,execution_node,phase);g01_complete=$true;g01_reader_cases=10;g01_windows=[long](($f.value.cases|Measure-Object actual_windows -Sum).Sum);g01_samples=[long](($f.value.cases|Measure-Object actual_samples -Sum).Sum);classifiers_accepted_before_Test=@($f.value.cases|Where-Object classifier_accepted_before_test).Count;independent_counts=$counts;scientific_scope='Diagnostic evaluations; numeric completeness does not imply classifier acceptance';queue_snapshot_record=$q.record;finalizer_record=$f.record;reader_owner_record=$o.record}
[IO.File]::WriteAllText("$dir\result.json",($v|ConvertTo-Json -Depth 7),[Text.UTF8Encoding]::new($false))
$dir=Join-Path $c 'combined-sdk255-launch-readback-01';if(Test-Path -LiteralPath $dir){throw 'launch readback exists'};New-Item -ItemType Directory -Path $dir|Out-Null
$owner=Receipt "$c\combined-sdk255-build-owner-01\result.json";$observer=Receipt "$c\p7-build255-auxiliary-observer-01\result.json"
$processes=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'"|Where-Object {$_.CommandLine -match '(prepare-and-build-combined-sdk255-02|observe-combined-build255-02)\.py'}|Select-Object ProcessId,ParentProcessId,CreationDate,ExecutablePath,CommandLine)
$state=[ordered]@{kind='axone_combined_sdk255_launch_metadata_readback';time_utc=(Get-Date).ToUniversalTime().ToString('o');models_executed_by_snapshot=$false;source_root_commit='1d437b4b11aa0d069bc42c2a471318b0a0160761';owner_phase=$owner.value.phase;owner_finished=$owner.value.finished;owner_complete=$owner.value.complete;owner_record=$owner.record;observer_record=$observer.record;processes=$processes;full_build_or_Native_accepted=$false}
[IO.File]::WriteAllText("$dir\result.json",($state|ConvertTo-Json -Depth 7),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{g01_complete=$true;g01_windows=$v.g01_windows;g01_samples=$v.g01_samples;classifiers_accepted=$v.classifiers_accepted_before_Test;independent_counts=$counts;build_phase=$owner.value.phase;build_finished=$owner.value.finished;build_error=$owner.value.error;observer_finished=$observer.value.finished;observer_error=$observer.value.error;process_count=$processes.Count}|ConvertTo-Json -Depth 4 -Compress