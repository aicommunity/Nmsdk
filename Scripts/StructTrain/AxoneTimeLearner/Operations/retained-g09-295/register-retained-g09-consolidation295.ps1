$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'server14_only'}
$ctl='C:\Projects\nmsdk-axone-control';$name='AX295-Retained-g09-Consolidation-n14-01'
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($null -ne $existing){throw 'fresh_task'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper'}
$text=@"
`$p=Start-Process -FilePath 'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe' -ArgumentList @('-I','-S','-B','$ctl\consolidate-retained-g09-295.py') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=0
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT5H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=$task.State;models_executed=$false;mapping_changed=$false}|ConvertTo-Json -Compress
