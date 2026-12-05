$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$node=$env:COMPUTERNAME.ToUpperInvariant()
$tag=if($node -eq 'AQUA3060'){'n15'}elseif($node -eq 'MINIPC'){'n08'}elseif($node -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong node'}
$group=if($tag -eq 'n15'){'g03'}elseif($tag -eq 'n08'){'g02'}else{'g01'};$items=@($group);if($tag -eq 'n15'){$items+=@('retained')}
$python=if($tag -eq 'n15'){'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'}else{'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'}
$drive=if($tag -eq 'n15'){'E:'}else{'Y:'};$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
foreach($key in $items){$name='AX235-First-Scientific-'+$key+'-01';try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
 $ready=$drive+'\Nmsdk-AxoneTimeLearner-Exchange\Control\first-science235-publications-v1\'+$key+'-'+$tag+'.json'
 if($key -eq 'retained'){$entry='Run-Server15RetainedMainGroup.py';$contract=$drive+'\Nmsdk-AxoneTimeLearner-Exchange\Control\retained-main-tails-230-01';$extra=",'--published-bin-commit',`$v.bin_commit,'--output','$ctl\qualified-science235-retained-first-owner-01'"}
 else{$entry='Run-AxonePeerMainEvaluationGroup.py';$contract=$drive+'\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-b80d969b-'+$key+'-'+$tag+'-01';$extra=''}
 $wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
 $text=@"
`$ErrorActionPreference='Stop';`$deadline=[DateTime]::UtcNow.AddHours(8)
while(`$true){
 if(Test-Path -LiteralPath '$ready'){
  `$v=Get-Content -LiteralPath '$ready' -Raw|ConvertFrom-Json
  if(`$v.complete -ne `$true -or `$v.node_tag -ne '$tag' -or `$v.bin_commit -notmatch '^[0-9a-f]{40}$'){throw 'Exact scientific publication receipt required'}
  break
 }
 if([DateTime]::UtcNow -gt `$deadline){throw 'Admission wait expired; no model restart is authorized'}
 Start-Sleep -Seconds 5
}
`$p=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$ctl\qualified-science234-source-01\$entry','--contract-directory','$contract'$extra) -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
 [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
 $d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=if($tag -eq 'n15'){1}else{0};$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT72H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
 $t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress
}
