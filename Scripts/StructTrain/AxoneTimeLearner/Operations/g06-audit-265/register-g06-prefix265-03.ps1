param([ValidatePattern('^[0-9]{2}$')][string]$Batch='03')
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$name='AX265-G06-Prefix-n15-'+$Batch
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($null -ne $existing){throw 'fresh_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$config=Join-Path $ctl ('g06-prefix265-source-'+$Batch+'\source.json')
if(-not (Test-Path -LiteralPath $config)){throw 'source_manifest_missing'}
$text=@"
`$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\audit-g06-prefix265-03.py','--config','$config') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$process.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT72H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=$task.State;run_level=1}|ConvertTo-Json -Compress
