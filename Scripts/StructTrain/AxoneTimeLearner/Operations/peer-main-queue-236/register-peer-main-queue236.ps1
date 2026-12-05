param([ValidateSet('Probe','Node','Authority')][string]$Mode='Node')
$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$node=$env:COMPUTERNAME.ToUpperInvariant()
$tag=if($node -eq 'AQUA3060'){'n15'}elseif($node -eq 'MINIPC'){'n08'}elseif($node -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong actual node'}
if($Mode -eq 'Authority' -and $tag -ne 'n15'){throw 'Only the archive authority publishes jobs'}
$python=if($tag -eq 'n15'){'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'}else{'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'}
$name='AX236-Queue-'+$Mode+'-'+$tag+'-01';$out=Join-Path $ctl ('peer-main-queue236-'+$Mode.ToLowerInvariant()+'-'+$tag+'-01')
$entry=if($Mode -eq 'Authority'){'Run-Server15PeerMainQueue.py'}else{'Run-AxonePeerMainQueueNode.py'};$extra=if($Mode -eq 'Probe'){",'--probe-only'"}else{''}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\');try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$wrapper=Join-Path $ctl ($name+'.ps1');if((Test-Path -LiteralPath $wrapper) -or (Test-Path -LiteralPath $out)){throw 'Own output already exists'}
$text=@"
`$p=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$ctl\peer-main-queue236-source-01\$entry','--output','$out'$extra) -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=if($tag -eq 'n15'){1}else{0};$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2
# Native has its unchanged24h limit. An observer must not kill a live group
# merely because its own Task Scheduler observation period expires.
$d.Settings.ExecutionTimeLimit=if($Mode -eq 'Probe'){'PT1H'}else{'PT0S'}
$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress
