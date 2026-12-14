$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$name='AX333-Feedback-Reference-SDK-n15-01'
$entry=Join-Path $ctl 'prepare-build-feedback-sdk-333.py'
$manifest=Join-Path $ctl 'feedback-sdk333-source-01\source.json'
if((Get-Item -LiteralPath $manifest).Length -gt 1MB){throw 'source_size_budget'}
$value=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
if($value.compiled_root -ne $value.producer_root){throw 'compiled_producer_mismatch'}
if((Get-Item -LiteralPath $entry).Length -ne $value.entry_record.bytes -or (Get-FileHash -LiteralPath $entry -Algorithm SHA256).Hash.ToLowerInvariant() -ne $value.entry_record.sha256){throw 'entry_differs'}
if(Test-Path -LiteralPath (Join-Path $ctl 'feedback-sdk333-owner-01')){throw 'fresh_owner_required'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing){throw 'fresh_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$template=@'
$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','{0}') -RedirectStandardOutput '{1}\{2}.stdout.log' -RedirectStandardError '{1}\{2}.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit $process.ExitCode
'@
$text=$template -f $entry,$ctl,$name
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT12H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=[int]$task.State;run_level=1;entry=$entry}|ConvertTo-Json -Compress
