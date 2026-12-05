$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
$jobs=@(@{name='AX232-Package-Actual-CPP33-Runtime-02';entry='package-new-host-runtime-225-02.py';args=@()},@{name='AX232-Prepare-Peer-CPP33-Contract-02';entry='prepare-new-host-metadata-contract-225-02.py';args=@('--producer-root','e5c6efb6f93f189576e0670728a79b573bbc811a','--producer-sha256','f0bd4ecd940628098c4b83bfef1d19ce9cc52e02eae1a16c0c99df3990c025d3')})
foreach($j in $jobs){try{$t=$f.GetTask($j.name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT2H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl ($j.name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$argtext=(@('-I','-S','-B',(Join-Path $ctl $j.entry))+$j.args|ForEach-Object {"'"+$_+"'"}) -join ','
$text="`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @($argtext) -RedirectStandardOutput '$ctl\$($j.name).stdout.log' -RedirectStandardError '$ctl\$($j.name).stderr.log' -WindowStyle Hidden -PassThru -Wait`nexit `$p.ExitCode`n"
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false));$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($j.name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$j.name;state=$t.State}|ConvertTo-Json -Compress}