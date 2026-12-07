param([switch]$ValidateOnly)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'node14_only'}
$control='C:\Projects\nmsdk-axone-control'
$own=Join-Path $control 'g14-first-native346-source-01'
$manifest=Join-Path $own 'source.json'
if((Get-Item -LiteralPath $manifest).Length -gt 1MB){throw 'manifest_size'}
$config=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
foreach($file in $config.files){$path=Join-Path $own $file.name;if((Get-Item $path).Length -ne $file.bytes -or (Get-FileHash $path).Hash.ToLowerInvariant() -ne $file.sha256){throw 'source_bytes'}}
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $control 'run-first-g14-346.py'
if((Get-Item $entry).Length -ne $config.entry_record.bytes -or (Get-FileHash $entry).Hash.ToLowerInvariant() -ne $config.entry_record.sha256){throw 'entry_bytes'}
$task='AX346-First-Native-g14-n14-01'
if(Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue){throw 'task_exists'}
$wrapper=Join-Path $control ($task+'.ps1')
foreach($path in @($wrapper,(Join-Path $control 'g14-first-native346-owner-01'),(Join-Path $control 'g14-first-native346-qualify-01'))){if(Test-Path $path){throw 'fresh_output'}}
$text=@'
$ErrorActionPreference='Stop'
$process=Start-Process -FilePath '{0}' -ArgumentList @('-I','-S','-B','{1}') -WorkingDirectory '{2}' -WindowStyle Hidden -PassThru -RedirectStandardOutput '{3}' -RedirectStandardError '{4}'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){{throw 'wrapper_exit_status_unknown'}}
exit $code
'@ -f $python,$entry,$control,(Join-Path $control ($task+'.stdout.log')),(Join-Path $control ($task+'.stderr.log'))
$tokens=$null;$errors=$null
$null=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'wrapper_syntax'}
if($ValidateOnly){[ordered]@{complete=$true;formatted_wrapper_parser_errors=$errors.Count;task_registered=$false}|ConvertTo-Json -Compress;exit 0}
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=0
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT0S'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe'
$action.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+$wrapper+'"';$action.WorkingDirectory=$control
$registered=$folder.RegisterTaskDefinition($task,$definition,2,'user',$null,3);$null=$registered.Run($null)
[ordered]@{task=$task;state=$registered.State;producer_root=$config.root_commit;models_executed_by_registrar=$false}|ConvertTo-Json -Compress
