$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$name='AX233-First-Serial-Host-Control-01'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$tag=if($env:COMPUTERNAME -eq 'MINIPC'){'n08'}elseif($env:COMPUTERNAME -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong node'}
$entry=Join-Path $ctl 'qualified-controls229-source-01\Run-AxoneQualifiedRuntimeGroup.py';$contract='Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\qualified-runtime-controls-v1\b80d969b\'+$tag
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=0;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT3H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl 'launch-first-serial-host-control233-01.ps1';if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$text=@"
`$p=Start-Process -FilePath 'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe' -ArgumentList @('-I','-S','-B','$entry','--contract-directory','$contract','--phase','serial') -RedirectStandardOutput '$ctl\first-serial-host-control233.stdout.log' -RedirectStandardError '$ctl\first-serial-host-control233.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress