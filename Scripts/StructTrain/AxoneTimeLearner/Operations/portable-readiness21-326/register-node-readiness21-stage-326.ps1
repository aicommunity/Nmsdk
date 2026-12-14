$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'server14_only'}
$ctl='C:\Projects\nmsdk-axone-control';$name='AX326-Readiness21-Stage-n14-01'
$source=Join-Path $ctl 'readiness21-node326-source-01'
$entry=Join-Path $source 'stage-node-readiness21-326.py'
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$manifest=Join-Path $source 'source.json'
if((Get-Item -LiteralPath $manifest).Length -gt 1MB){throw 'source_size_budget'}
$value=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
if((Get-Item -LiteralPath $entry).Length -ne $value.entry_record.bytes -or (Get-FileHash -LiteralPath $entry -Algorithm SHA256).Hash.ToLowerInvariant() -ne $value.entry_record.sha256){throw 'entry_differs'}
if(Test-Path -LiteralPath (Join-Path $ctl 'readiness21-node326-owner-01')){throw 'fresh_owner_required'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing){throw 'fresh_task_required'}
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
$text=@"
`$process=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$entry') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$process.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=0
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT2H'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
[pscustomobject]@{task=$name;state=[int]$task.State;run_level=0;entry=$entry}|ConvertTo-Json -Compress
