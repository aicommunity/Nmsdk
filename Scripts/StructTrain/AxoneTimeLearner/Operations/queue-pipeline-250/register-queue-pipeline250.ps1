$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$name='AX250-Queue-Pipeline-n15-01'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Only server15'}
$accepted=Get-Content -LiteralPath (Join-Path $ctl 'queue-pipeline250-source-qualification-01\result.json') -Raw|ConvertFrom-Json
$fence=Get-Content -LiteralPath (Join-Path $ctl 'queue-pipeline250-fence-01\result.json') -Raw|ConvertFrom-Json
if(!$accepted.finished -or !$accepted.complete -or $accepted.source_tests_passed -ne 31 -or !$fence.complete -or $fence.models_stopped){throw 'Actual source qualification and exact observer fence required'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$exists=$f.GetTask($name)}catch{$exists=$null};if($null -ne $exists){throw 'Task already exists'}
$wrapper=Join-Path $ctl ($name+'.ps1');$out=Join-Path $ctl 'peer-main-queue250-authority-n15-01'
if((Test-Path -LiteralPath $wrapper) -or (Test-Path -LiteralPath $out)){throw 'Fresh successor required'}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\queue-pipeline250-source-qualification-01\source\Run-Server15PeerMainQueuePipeline.py','--output','$out') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
$tokens=$null;$parseErrors=$null;$null=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count){throw 'Generated authority wrapper syntax is invalid'}
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT0S'
$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress
