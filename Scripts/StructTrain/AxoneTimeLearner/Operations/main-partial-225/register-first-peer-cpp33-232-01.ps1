$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$name='AX232-First-Real-Peer-CPP33-01'
$p=Join-Path $ctl 'host-peer-runtime-stage225-01\result.json';$proof=Get-Content -LiteralPath $p -Raw|ConvertFrom-Json;if(!$proof.finished -or !$proof.complete -or $proof.error){throw 'Complete private runtime stage required'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=0;$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT1H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$wrapper=Join-Path $ctl 'launch-first-host-cpp33-peer232-01.ps1';if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$text=@"
`$p=Start-Process -FilePath 'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe' -ArgumentList @('-I','-S','-B','$ctl\host-cpp33-232-01\Run-AxoneHostMetadataWorker.py','--contract','Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-host-metadata-225-01\contract.json') -RedirectStandardOutput '$ctl\host-cpp33-peer232.stdout.log' -RedirectStandardError '$ctl\host-cpp33-peer232.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress