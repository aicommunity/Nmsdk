param([Parameter(Mandatory=$true)][string]$TaskName,[Parameter(Mandatory=$true)][string]$Entry,[string]$Phase='')
$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control'
if($env:COMPUTERNAME -ne 'AQUA3060' -or $TaskName -notmatch '^AX234-[A-Za-z0-9-]+$' -or $Entry -notmatch '^[A-Za-z0-9-]+\.py$' -or $Phase -notin @('','serial','parallel')){throw 'Own metadata scope required'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$t=$f.GetTask($TaskName)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT10H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl ($TaskName+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$extra=if($Phase){",'--phase','$Phase'"}else{''}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\$Entry'$extra) -RedirectStandardOutput '$ctl\$TaskName.stdout.log' -RedirectStandardError '$ctl\$TaskName.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($TaskName,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$TaskName;state=$t.State}|ConvertTo-Json -Compress
