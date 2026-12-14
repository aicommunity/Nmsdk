$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$name='AX319-Queue-Successor-n15-01'
$source='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\closed-reader319-source-01\source'
$entry=Join-Path $source 'closed_reader_launch319.py'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
if(Test-Path -LiteralPath (Join-Path $ctl 'closed-reader319-runtime-owner-01')){throw 'fresh_runtime_owner_required'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing){throw 'fresh_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$text=@"
`$process=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$entry') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$process.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT170H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=[int]$task.State;run_level=1;entry=$entry}|ConvertTo-Json -Compress
