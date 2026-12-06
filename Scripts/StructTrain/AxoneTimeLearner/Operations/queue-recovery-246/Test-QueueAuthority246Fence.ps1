param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Only server15'}
$ctl='C:\Projects\nmsdk-axone-control';$full=[IO.Path]::GetFullPath($Output)
if(!$full.StartsWith($ctl+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $full)){throw 'Fresh own fence output required'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$old=$s.GetFolder('\').GetTask('AX236-Queue-Authority-n15-01')
if($old.State -eq 4 -or $old.LastTaskResult -ne 1){throw 'Original failed task must be terminal'}
$proc=Get-Process -Id 11960 -ErrorAction SilentlyContinue
$same=$false;if($null -ne $proc){$same=([DateTimeOffset]$proc.StartTime.ToUniversalTime()).ToUnixTimeMilliseconds() -eq 1796506563821}
if($same){throw 'Original observer process still exists'}
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$bin=(& $git -c gc.auto=0 -C 'C:\Projects\nmsdk-axone-timelearner\Bin' rev-parse refs/heads/work/axone_timelearner/236-main-peer-dispatch).Trim()
if($LASTEXITCODE -or $bin -ne '9b515db21b73d03de3cb59d4ea59e97133222918'){throw 'Private publication branch already advanced'}
$p=Join-Path $ctl 'peer-main-queue236-authority-n15-01\result.json'
$record=[ordered]@{bytes=(Get-Item -LiteralPath $p).Length;sha256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$value=[ordered]@{kind='axone_queue_authority_bootstrap_fence';complete=$true;models_executed=$false;
 original_task_not_running=$true;original_process_absent=$true;original_pid_reused=($null -ne $proc);
 original_task_result=$old.LastTaskResult;original_task_state=$old.State;predecessor_record=$record;private_bin_commit=$bin;
 checked_utc=[DateTime]::UtcNow.ToString('o')}
[IO.File]::WriteAllText($full,(($value|ConvertTo-Json -Depth 5)+"`n"),[Text.UTF8Encoding]::new($false))
Write-Output 'Original observer fenced; no model was started or stopped.'
