$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control';$name='AX227-Qualify-CPP51-Declaration-02'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
foreach($n in @('qualify-retained-main-contract-227-02.py')){if(!(Test-Path -LiteralPath (Join-Path $ctl $n))){throw ('Missing source input '+$n)}}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT3H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl 'launch-retained-main-contract227-02.ps1';if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$text=@"
`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\qualify-retained-main-contract-227-02.py') -RedirectStandardOutput '$ctl\retained-main-contract227-02.stdout.log' -RedirectStandardError '$ctl\retained-main-contract227-02.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress