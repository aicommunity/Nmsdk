$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$node=$env:COMPUTERNAME.ToUpperInvariant()
$tag=if($node -eq 'AQUA3060'){'n15'}elseif($node -eq 'MINIPC'){'n08'}elseif($node -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong node'}
$roots=if($tag -eq 'n15'){@('b80d969b','63e99adf')}else{@('b80d969b')}
$python=if($tag -eq 'n15'){'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'}else{'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'}
$drive=if($tag -eq 'n15'){'E:'}else{'Y:'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
foreach($root in $roots){$name='AX234-First-Ten-Control-V3-'+$root+'-01';try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
 $contract=$drive+'\Nmsdk-AxoneTimeLearner-Exchange\Control\qualified-runtime-controls-v3\'+$root+'\'+$tag
 $wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
 $text=@"
`$p=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$ctl\qualified-control234-source-02\Run-AxoneQualifiedRuntimeGroup.py','--contract-directory','$contract','--phase','parallel') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
 [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
 $d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=if($tag -eq 'n15'){1}else{0};$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT8H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
 $t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress
}
