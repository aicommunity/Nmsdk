Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$name='AX278-Queue-Node-n15-02'
$output=Join-Path $ctl 'peer-main-queue236-node-n15-02'
if(Test-Path -LiteralPath $output){throw 'fresh_poller_output_required'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($null -ne $existing){throw 'fresh_poller_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','C:\Projects\nmsdk-axone-control\peer-main-queue236-source-01\Run-AxonePeerMainQueueNode.py','--output','$output') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT336H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=$task.State;output=$output;source_unchanged=$true;source_commit='174170e8c61427766897a4c3b658dc0b8ef3a3a1'}|ConvertTo-Json -Compress
