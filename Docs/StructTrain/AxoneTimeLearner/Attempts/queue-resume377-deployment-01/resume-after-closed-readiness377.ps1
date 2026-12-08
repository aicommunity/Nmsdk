param([switch]$InsideTask,[switch]$ValidateOnly)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control'
$own=Join-Path $ctl 'queue-resume377-source-01'
$review=Join-Path $ctl 'queue-resume377-n14-01'
$output=Join-Path $ctl 'peer-main-queue236-node-n14-03'
$task='AX377-Closed-Readiness-P6-Resume-n14-01'
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$old=Join-Path $ctl 'peer-main-queue236-source-01'
function Small([string]$p){if((Get-Item -LiteralPath $p).Length -gt 1MB){throw 'metadata_bound'};return ([IO.File]::ReadAllText($p)|ConvertFrom-Json)}
function Record([string]$p){if((Get-Item -LiteralPath $p).Length -gt 1MB){throw 'record_bound'};return [ordered]@{bytes=(Get-Item -LiteralPath $p).Length;sha256=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()}}
function Match([string]$p,[string]$sha){$r=Record $p;if($r.sha256 -ne $sha){throw ('record_changed:'+ $p)};return $r}
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'node14_only'}
$config=Small (Join-Path $own 'source.json')
foreach($r in $config.files){$null=Match (Join-Path $own $r.name) $r.sha256}
if(!$InsideTask){
 $tokens=$null;$errors=$null;$null=[Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'wrapper_parser'}
 if($ValidateOnly){[pscustomobject]@{complete=$true;parser_errors=0;task_registered=$false}|ConvertTo-Json -Compress;exit 0}
 if((Test-Path -LiteralPath $review) -or (Test-Path -LiteralPath $output) -or (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue)){throw 'fresh_resume_required'}
 $service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\');$d=$service.NewTask(0)
 $d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=0
 $d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT0S'
 $d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+$PSCommandPath+'" -InsideTask';$a.WorkingDirectory=$ctl
 $registered=$folder.RegisterTaskDefinition($task,$d,2,'user',$null,3);$null=$registered.Run($null)
 [pscustomobject]@{task=$task;state=$registered.State;fresh_output=$output}|ConvertTo-Json -Compress;exit 0
}
if((Test-Path -LiteralPath $review) -or (Test-Path -LiteralPath $output)){throw 'fresh_actual_resume_required'}
$null=New-Item -ItemType Directory -Path $review
$s=[ordered]@{kind='axone_closed_readiness_queue_resumption377';finished=$false;complete=$false;models_executed_by_wrapper=$false;old_claims=@();original_readiness_engineering_gate_accepted=$false}
function Save-State{[IO.File]::WriteAllText((Join-Path $review 'result.json'),($s|ConvertTo-Json -Depth 7)+[char]10,[Text.UTF8Encoding]::new($false))}
Save-State
try{
 if(@(Get-CimInstance Win32_Process -Filter "Name='python.exe'"|Where-Object {$_.CommandLine -like '*Run-AxonePeerMainQueueNode.py*'}).Count){throw 'old_qualified_poller_still_running'}
 $s.original_source=Match (Join-Path $old 'source.json') 'bf7b7998692c15e56db4b2dfe2efe50db8280ea4f01f466f8411dbf7504d55c5'
 $decl=Small (Join-Path $old 'source.json')
 if($decl.producer_source_commit -ne '174170e8c61427766897a4c3b658dc0b8ef3a3a1' -or @($decl.files).Count -ne 5){throw 'unchanged_qualified_source_required'}
 foreach($r in $decl.files){$null=Match (Join-Path $old $r.name) $r.sha256}
 $entry=Join-Path $old 'Run-AxonePeerMainQueueNode.py';$s.original_entry=Match $entry 'a8e8735e994998bf4e9b2243aacc25c8fb343889c6861af689fb71bf20c16838'
 $central='Y:\Nmsdk-AxoneTimeLearner-Data'
 $lifecyclePath=Join-Path $central 'Reviews\readiness21-lifecycle369-01\verification.json'
 $null=Match $lifecyclePath 'a70627987f2c8c6a65fd9f67439af61669638d2db71ce44d310b458adcd9f7a8'
 $lifecycle=Small $lifecyclePath
 if($lifecycle.kind -ne 'axone_readiness21_closed_lifecycle' -or !$lifecycle.complete -or !$lifecycle.finished -or !$lifecycle.independent_reading_complete -or !$lifecycle.capture_complete -or !$lifecycle.junit_complete -or !$lifecycle.compiled_sdk_unchanged -or $lifecycle.engineering_gate_accepted -ne $false -or $lifecycle.full_P8_accepted -ne $false -or $lifecycle.capacity_settlement.reserved_bytes -ne 0){throw 'closed_independent_readiness_lifecycle_required'}
 $s.readiness_lifecycle=Record $lifecyclePath
 $nativePath=Join-Path $ctl 'portable-native364-owner-01\result.json';$native=Small $nativePath;$nj=$native.owned_job
 if(!$native.finished -or $native.complete -ne $false -or $nj.execution -ne 'process_error' -or $nj.returncode -ne 1 -or $nj.validity -ne 'valid' -or !$nj.all_processes_closed -or $nj.descendants_terminated){throw 'original_negative_native_not_closed'}
 $s.original_native=Record $nativePath
 $exportPath=Join-Path $ctl 'readiness21-export368-owner-01\result.json';$export=Small $exportPath;$ej=$export.owned_job
 if(!$export.finished -or !$export.complete -or $ej.execution -ne 'completed' -or $ej.returncode -ne 0 -or !$ej.all_processes_closed -or $ej.descendants_terminated){throw 'exporter_not_naturally_closed'}
 $s.closed_export=Record $exportPath
 foreach($pair in @(@(5712,'134411766234287930'),@(22888,'134411759820249011'),@(3348,'134411851423684289'),@(27060,'134411851418470819'))){
  $p=Get-Process -Id $pair[0] -ErrorAction SilentlyContinue
  if($p -and $p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -eq $pair[1]){throw 'original_readiness_process_still_live'}
 }
 $claims=Join-Path $ctl 'main-peer-queue-executions-v1'
 $expected=@('peer-main-b80d969b-g04-n14-01.json','peer-main-b80d969b-g07-n14-01.json','peer-main-b80d969b-g09-n14-01.json','peer-main-b80d969b-g14-n14-01.json')
 $actual=@(Get-ChildItem -LiteralPath $claims -File)
 if($actual.Count -ne 4 -or @(Compare-Object @($actual.Name|Sort-Object) @($expected|Sort-Object)).Count){throw 'exact_four_old_claims_required'}
 foreach($claim in $actual){$v=Small $claim.FullName;$previous=[IO.Path]::GetFullPath([string]$v.output)
  $p1=Join-Path $ctl 'peer-main-queue236-node-n14-01\';$p2=Join-Path $ctl 'peer-main-queue236-node-n14-02\'
  if($v.execution_node -ne 'RYZEN7-5825U' -or ($v.group_name+'.json') -ne $claim.Name -or !($previous.StartsWith($p1,[StringComparison]::OrdinalIgnoreCase) -or $previous.StartsWith($p2,[StringComparison]::OrdinalIgnoreCase))){throw 'old_claim_identity_or_scope'}
  $closedPath=Join-Path $previous 'result.json';$closed=Small $closedPath
  if(!$closed.finished -or !$closed.group_exit_observed){throw 'old_claim_not_closed'}
  $s.old_claims+=,[ordered]@{name=$claim.Name;record=(Record $claim.FullName);closed_record=(Record $closedPath);original_returncode=$closed.returncode}
 }
 foreach($folder in @('peer-main-queue236-node-n14-01','peer-main-queue236-node-n14-02')){if(!(Small (Join-Path $ctl ($folder+'\result.json'))).finished){throw 'previous_poller_not_closed'}}
 $s.phase='starting_unchanged_qualified_poller';Save-State
 $p=Start-Process -FilePath $python -ArgumentList @('-I','-S','-B',$entry,'--output',$output) -WorkingDirectory $ctl -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $review 'poller.stdout.log') -RedirectStandardError (Join-Path $review 'poller.stderr.log')
 $retainedHandle=$p.Handle;$s.pid=$p.Id;$s.creation_filetime=$p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString();$s.phase='qualified_poller_running';Save-State
 foreach($claim in $s.old_claims){$null=Match (Join-Path $claims $claim.name) $claim.record.sha256}
 $p.WaitForExit();$code=$p.ExitCode;if($null -eq $code){throw 'poller_exit_unknown'}
 $s.returncode=$code;$s.complete=($code -eq 0);$s.phase='qualified_poller_closed'
}catch{$s.error=$_.Exception.ToString();$s.finished=$true;Save-State;exit 1}
$s.finished=$true;Save-State;if($s.complete){exit 0}else{exit 1}
