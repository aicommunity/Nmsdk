param([Parameter(Mandatory=$true)][ValidateSet('Controller','Handoff')][string]$Mode)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$source=Join-Path $ctl 'native-sequence288-source-01'
$entry=Join-Path $source 'run-native-sequence-288.py'
$qualification=Join-Path $ctl 'native-sequence288-qualification-owner-01\result.json'
if((Get-Item -LiteralPath $qualification).Length -gt 1MB){throw 'oversize_qualification'}
$q=ConvertFrom-Json ([IO.File]::ReadAllText($qualification))
if(-not $q.finished -or -not $q.complete -or -not $q.owned_job.all_processes_closed){throw 'qualified_source_required'}
if($Mode -eq 'Controller'){
 $name='AX288-Native-Sequence-n15-01';$argument='--controller';$limit='PT96H'
 $output=Join-Path $ctl 'native-sequence288-owner-01'
}else{
 $name='AX288-Idle-Handoff-n15-01';$argument='--handoff';$limit='PT1H'
 $output=Join-Path $ctl 'native-sequence288-handoff-owner-01'
 $ready=Join-Path $ctl 'native-sequence288-owner-01\ready.json'
 if((Get-Item -LiteralPath $ready).Length -gt 1MB){throw 'oversize_ready'}
 $r=ConvertFrom-Json ([IO.File]::ReadAllText($ready))
 if(-not $r.awaiting_metadata_handoff -or -not $r.source_admission_verified){throw 'ready_controller_required'}
}
if(Test-Path -LiteralPath $output){throw 'fresh_output_required'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($null -ne $existing){throw 'fresh_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1')
if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$entry','$argument') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0)
$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit=$limit
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=[int]$task.State;output=$output;mode=$Mode;execution_limit=$limit}|ConvertTo-Json -Compress
