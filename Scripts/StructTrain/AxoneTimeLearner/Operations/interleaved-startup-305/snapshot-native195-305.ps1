$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$attempt='E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\interleaved-foundations195-732244a2-01'
$out=Join-Path $ctl 'native195-snapshot305-01'
if(Test-Path -LiteralPath $out){throw 'fresh_snapshot_required'}
function Record-Small([string]$Path){
 $item=Get-Item -LiteralPath $Path;if($item.Length -gt 65536){throw 'small_input_budget'}
 return [ordered]@{path=$Path;bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$log=Join-Path $attempt 'native-gate\process\stdout.log'
$gatePath=Join-Path $attempt 'result.json';$processPath=Join-Path $attempt 'native-gate\process\result.json'
$records=@((Record-Small $log),(Record-Small $gatePath),(Record-Small $processPath))
$gate=[IO.File]::ReadAllText($gatePath)|ConvertFrom-Json
$process=[IO.File]::ReadAllText($processPath)|ConvertFrom-Json
if(-not $gate.complete -or $gate.native_checks_passed -or $gate.gate.inventory.expected -ne 195 -or $gate.gate.inventory.observed -ne 195){throw 'native_inventory_not_closed_negative195'}
if(-not $process.all_processes_closed -or $process.descendants_terminated -or $process.returncode -ne 1 -or $process.validity -ne 'valid'){throw 'native_process_not_closed'}
$lines=[IO.File]::ReadAllLines($log);$active='';$errors=@();$failed=@()
foreach($item in $lines){$line=[string]$item
 if($line -match '^\[ RUN\s+\]\s+(.+)$'){$active=$Matches[1];$errors=@()}
 elseif($line -match '^\[  FAILED  \]\s+(.+)\s+\((\d+) ms\)$'){
  if($Matches[1] -ne $active){throw 'test_boundary_mismatch'};$wall=[int]$Matches[2]
  $text=[string]::Join([char]10,$errors)
  $kind=if($text -match 'axone_(local_source|training)_pattern_changed'){'startup_packet'}elseif($text -match 'error: Value of: banks?'){'bank_write_assertion'}elseif($text -match 'axone_probe_fixture_output'){'fixture_output'}else{'unclassified'}
  $failed += [ordered]@{test=$active;wall_ms=$wall;category=$kind;errors=$errors}
 }elseif($line -match 'error:|Actual:|Expected:'){$errors += [string]$line}
}
if($failed.Count -ne 20 -or @($lines|Where-Object {$_ -eq '[  PASSED  ] 175 tests.'}).Count -ne 1){throw 'summary_mismatch'}
if(@(Compare-Object @($failed|ForEach-Object {$_.test}) @($gate.gate.inventory.failed_test_ids)).Count -ne 0){throw 'gate_failures_mismatch'}
$counts=[ordered]@{};foreach($kind in @('startup_packet','bank_write_assertion','fixture_output','unclassified')){$counts[$kind]=@($failed|Where-Object {$_.category -eq $kind}).Count}
if($counts.startup_packet -ne 13 -or $counts.bank_write_assertion -ne 6 -or $counts.fixture_output -ne 1 -or $counts.unclassified -ne 0){throw 'unexpected_failure_categories'}
foreach($r in $records){$again=Record-Small $r.path;if($again.bytes -ne $r.bytes -or $again.sha256 -ne $r.sha256){throw 'closed_primary_changed'}}
$ownerPath=Join-Path $ctl 'interleaved195270-native-owner-02\result.json';$ownerRecord=Record-Small $ownerPath;$owner=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json
$value=[ordered]@{kind='axone_native195_closed_process_failure_snapshot';schema_version=1;observed_utc=[DateTime]::UtcNow.ToString('o');compiled_root='732244a2a3cb8c120225db88d2a6e19ebfb1a3d7';expected=195;observed=195;passed=175;failed=20;failure_categories=$counts;failures=$failed;closed_primary_records=$records;native_process_all_closed=$true;native_process_times=$process.process_times;native_wall_seconds=$process.wall_seconds;outer_owner_record=$ownerRecord;outer_owner_finished_at_snapshot=[bool]$owner.finished;outer_owner_accepted=$false;tests_repeated=$false;models_executed_by_snapshot=$false;scientific_verdict=$null;full_P8_accepted=$false}
New-Item -ItemType Directory -Path $out|Out-Null
[IO.File]::WriteAllText((Join-Path $out 'snapshot.json'),(($value|ConvertTo-Json -Depth 6)+[char]10),[Text.UTF8Encoding]::new($false))
Copy-Item -LiteralPath $gatePath -Destination (Join-Path $out 'gate-result.json')
Copy-Item -LiteralPath $processPath -Destination (Join-Path $out 'native-process-result.json')
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $out 'snapshot-native195-305.ps1')
[ordered]@{passed=175;failed=20;failure_categories=$counts;snapshot=(Record-Small (Join-Path $out 'snapshot.json'))}|ConvertTo-Json -Depth 4 -Compress
