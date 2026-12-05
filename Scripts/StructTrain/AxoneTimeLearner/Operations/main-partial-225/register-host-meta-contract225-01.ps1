$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control';$name='AX225-Prepare-New-Peer-CPP33-Contract-01'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
foreach($n in @('prepare-new-host-metadata-contract-225.py','--producer-root','e5c6efb6f93f189576e0670728a79b573bbc811a','--producer-sha256','f0bd4ecd940628098c4b83bfef1d19ce9cc52e02eae1a16c0c99df3990c025d3')){if(!(Test-Path -LiteralPath (Join-Path $ctl $n))){throw ('Missing source input '+$n)}}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT10H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl 'launch-host-meta-contract225-01.ps1';if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\prepare-new-host-metadata-contract-225.py','--producer-root','e5c6efb6f93f189576e0670728a79b573bbc811a','--producer-sha256','f0bd4ecd940628098c4b83bfef1d19ce9cc52e02eae1a16c0c99df3990c025d3') -RedirectStandardOutput '$ctl\host-meta-contract225.stdout.log' -RedirectStandardError '$ctl\host-meta-contract225.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress