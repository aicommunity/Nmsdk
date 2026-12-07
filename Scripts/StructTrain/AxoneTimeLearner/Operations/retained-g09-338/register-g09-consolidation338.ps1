$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'node14_only'}
$task='AX338-Retained-g09-Consolidation-n14-01'
if(Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue){throw 'task_exists'}
$control='C:\Projects\nmsdk-axone-control'
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$entry=Join-Path $control 'consolidate-retained-g09-338.py'
$wrapper=Join-Path $control ($task+'.ps1')
if(Test-Path -LiteralPath $wrapper){throw 'wrapper_exists'}
if(!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $entry)){throw 'missing_source_or_python'}
$text=@'
$ErrorActionPreference='Stop'
$p=Start-Process -FilePath '{0}' -ArgumentList @('-B','{1}') -WorkingDirectory '{2}' -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput '{3}' -RedirectStandardError '{4}'
exit $p.ExitCode
'@ -f $python,$entry,$control,(Join-Path $control ($task+'.stdout.log')),(Join-Path $control ($task+'.stderr.log'))
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$tokens=$null;$errors=$null
$null=[Management.Automation.Language.Parser]::ParseFile($wrapper,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'wrapper_syntax'}
$action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"') -WorkingDirectory $control
$principal=New-ScheduledTaskPrincipal -UserId 'User' -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Hours 5) -MultipleInstances IgnoreNew -Hidden -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$null=Register-ScheduledTask -TaskName $task -Action $action -Principal $principal -Settings $settings
Start-ScheduledTask -TaskName $task
[pscustomobject]@{task=$task;state=[string](Get-ScheduledTask -TaskName $task).State;models_executed=$false}|ConvertTo-Json -Compress
