$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control'
$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B',"$ctl\check-retained-build-launchers227.py") -RedirectStandardOutput "$ctl\retained-launcher227-check.stdout.log" -RedirectStandardError "$ctl\retained-launcher227-check.stderr.log" -WindowStyle Hidden -PassThru -Wait
if($p.ExitCode){throw 'Launcher syntax check failed'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
$items=@(@{name='AX227-First-Retained-Main-Build-01';stem='retained-main-build227-01';entry='run-first-retained-main-build-227.py'},@{name='AX227-Query-Only-Retained-Build-Auxiliary-01';stem='retained-main-build-observer227-01';entry='observe-first-retained-main-build-227.py'})
foreach($item in $items){
 try{$t=$f.GetTask($item.name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
 $d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=1;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT8H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $wrapper=Join-Path $ctl ('launch-'+$item.stem+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
 $text="`$p=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\$($item.entry)') -RedirectStandardOutput '$ctl\$($item.stem).stdout.log' -RedirectStandardError '$ctl\$($item.stem).stderr.log' -WindowStyle Hidden -PassThru -Wait`nexit `$p.ExitCode`n"
 [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false));$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
 $t=$f.RegisterTaskDefinition($item.name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$item.name;state=$t.State}|ConvertTo-Json -Compress
}
