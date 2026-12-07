$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$OutputEncoding=[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$base='C:\Projects\TimeLearnerWorker';$runtime=$base+'\runtime-a6';$source=$base+'\source-4b4f32262-a4';$prior=$base+'\jobs\windows-bootstrap-a6';$out=$base+'\jobs\windows-native-bootstrap-a1'
if(Test-Path -LiteralPath $out){throw 'existing_native_attempt_must_not_restart'}
if(-not(Test-Path -LiteralPath ($prior+'\terminal.json')) -or -not(Test-Path -LiteralPath ($prior+'\build-completed.txt'))){throw 'build_not_closed_complete'}
$owned=Get-Content -LiteralPath ($prior+'\owned-child.json') -Raw|ConvertFrom-Json
$active=Get-CimInstance Win32_Process -Filter ('ProcessId='+$owned.pid)
if($active -and $active.CreationDate.ToUniversalTime().ToString('o') -eq $owned.start_utc){throw 'owned_build_still_live'}
[IO.Directory]::CreateDirectory($out)|Out-Null
function Record($name,$value){[IO.File]::WriteAllText(($out+'\'+$name),($value|ConvertTo-Json -Depth 15),[Text.UTF8Encoding]::new($false))}
function Read-Git([string]$p,[string[]]$a){$v=@(& git.exe -C $p @a);if($LASTEXITCODE){throw 'git_read_failed'};return ,$v}
function Closure {
 $closure=[ordered]@{};foreach($n in @('','Rdk','Bin','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib')){$p=if($n){$source+'/'+$n}else{$source};$head=(Read-Git $p @('rev-parse','HEAD'))[0];$status=Read-Git $p @('status','--porcelain','--untracked-files=no');if($status.Count){throw ('dirty_source:'+ $n)};if($n -and -not((Read-Git $source @('ls-tree','HEAD','--',$n))[0].Contains($head))){throw 'gitlink_mismatch'};$closure[$n]=@{head=$head;clean=$true}};return $closure
}
function Runtime-Inventory {
 $files=@();foreach($p in Get-ChildItem -LiteralPath $runtime -File){if($p.Extension -in @('.exe','.dll','.ini')){$files+=@{name=$p.Name;bytes=$p.Length;sha256=(Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}}};return ,$files
}
$passed=$false;$child=$null
try {
 $identity=Closure;if($identity[''].head -ne 'a1d722259a6fe89a91a289080aa546168be5966a'){throw 'source_revision_mismatch'};Record 'source-before.json' $identity
 $before=Runtime-Inventory;Record 'runtime-before.json' $before;Record 'build-terminal-original.json' (Get-Content -LiteralPath ($prior+'\terminal.json') -Raw|ConvertFrom-Json)
 Record 'owner.json' @{pid=$PID;start_utc=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');host=$env:COMPUTERNAME;scientific_worker_admitted=$false;os_memory_quota_enforced=$false;actual_loaded_dll_capture=$false}
 $cases=@(@{name='probe-algorithms';exe='Test_PulseLib_ProbeAlgorithms.exe';filter='*';expected=34;seconds=180},@{name='dataset-clock';exe='Test_PulseLib_StorageComponents.exe';filter='DatasetClockOrigin.*:DatasetClockExtended.*';expected=20;seconds=1200})
 foreach($case in $cases){
  $exe=$runtime+'\'+$case.exe;if(-not(Test-Path -LiteralPath $exe)){throw 'native_executable_missing'}
  $xml=$out+'\'+$case.name+'.xml';$arguments=@(('--gtest_filter='+$case.filter),('--gtest_output=xml:'+$xml))
  if($case.name -eq 'dataset-clock'){$env:TIMELEARNER_EXECUTION_OUTPUT=$out+'\clock-traces';[IO.Directory]::CreateDirectory($env:TIMELEARNER_EXECUTION_OUTPUT)|Out-Null}
  Record ($case.name+'-command.json') @{executable=$exe;arguments=$arguments;working_directory=$runtime;expected_tests=$case.expected;maximum_wall_seconds=$case.seconds;capture_handshake_requested=$false;scope='Windows bootstrap only; no scientific worker admission'}
  $child=Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $runtime -PassThru -WindowStyle Hidden -RedirectStandardOutput ($out+'\'+$case.name+'.stdout.log') -RedirectStandardError ($out+'\'+$case.name+'.stderr.log')
  # Cache the live handle before waiting: Refresh may discard the native exit code.
  $handle=$child.Handle;$start=$child.StartTime.ToUniversalTime().ToString('o');Record ($case.name+'-owned.json') @{pid=$child.Id;start_utc=$start;executable=$exe}
  $clock=[Diagnostics.Stopwatch]::StartNew();$peak=0
  while(-not $child.WaitForExit(500)){
   $child.Refresh();$peak=[Math]::Max($peak,$child.WorkingSet64)
   Record 'heartbeat.json' @{time_utc=[DateTime]::UtcNow.ToString('o');case=$case.name;child_pid=$child.Id;wall_seconds=$clock.Elapsed.TotalSeconds;peak_working_set_bytes=$peak}
   if($clock.Elapsed.TotalSeconds -gt $case.seconds){$same=Get-Process -Id $child.Id -ErrorAction SilentlyContinue;if($same -and $same.StartTime.ToUniversalTime().ToString('o') -eq $start){Stop-Process -Id $child.Id -Force};throw 'owned_native_test_timeout'}
  }
  $child.WaitForExit();$code=$child.ExitCode
  Record ($case.name+'-process.json') @{pid=$child.Id;start_utc=$start;closed=$child.HasExited;exit_code=$code;wall_seconds=$clock.Elapsed.TotalSeconds;peak_working_set_bytes=$peak}
  if($null -eq $code -or $code -ne 0){throw ('native_process_failed:'+ $case.name+':'+$code)}
  [xml]$result=Get-Content -LiteralPath $xml -Raw;$suite=$result.testsuites
  $record=@{tests=[int]$suite.tests;failures=[int]$suite.failures;errors=[int]$suite.errors;disabled=[int]$suite.disabled;skipped=@($suite.SelectNodes('.//skipped')).Count;expected=$case.expected};Record ($case.name+'-junit.json') $record
  if($record.tests -ne $case.expected -or $record.failures -ne 0 -or $record.errors -ne 0 -or $record.disabled -ne 0 -or $record.skipped -ne 0){throw ('native_junit_failed:'+ $case.name)}
  Write-Output ('PASSED '+$case.name+' '+$record.tests)
 }
 $after=Runtime-Inventory;Record 'runtime-after.json' $after
 if(($before|ConvertTo-Json -Depth 10 -Compress) -cne ($after|ConvertTo-Json -Depth 10 -Compress)){throw 'runtime_changed_during_native_checks'}
 $identityAfter=Closure;Record 'source-after.json' $identityAfter
 if(($identity|ConvertTo-Json -Depth 10 -Compress) -cne ($identityAfter|ConvertTo-Json -Depth 10 -Compress)){throw 'sources_changed_during_native_checks'}
 $passed=$true
} catch {Record 'exception.json' @{message=$_.Exception.Message;stack=$_.ScriptStackTrace};Write-Output $_.Exception.Message} finally {
 Record 'terminal.json' @{native_bootstrap_passed=$passed;actual_loaded_dll_capture=$false;scientific_worker_admitted=$false;scientific_experiments_executed=$false;scientific_verdict=$null;whole_plan_complete=$false};Write-Output ('CLOSED native_bootstrap_passed='+$passed)
}
