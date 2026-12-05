$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
foreach($scenario in @('host33','arbor115')){
 $name='AX225-First-Built-Engineering-'+$scenario+'-01'
 try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
 $d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT13H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $wrapper=Join-Path $ctl ('launch-first-engineering225-'+$scenario+'-01.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
 $text="`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\wait-first-built-engineering-native-225.py','--scenario','$scenario') -RedirectStandardOutput '$ctl\first-engineering225-$scenario.stdout.log' -RedirectStandardError '$ctl\first-engineering225-$scenario.stderr.log' -WindowStyle Hidden -PassThru -Wait`nexit `$p.ExitCode`n"
 [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false));$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
 $t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress
}
