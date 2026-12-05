$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control'
$node=$env:COMPUTERNAME.ToUpperInvariant();$tag=if($node -eq 'AQUA3060'){'n15'}elseif($node -eq 'MINIPC'){'n08'}elseif($node -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong node'}
$roots=if($node -eq 'AQUA3060'){@('b80d969b','63e99adf')}else{@('b80d969b')}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
foreach($root in $roots){$name='AX233-First-Ten-Control-V2-'+$root+'-01';try{$t=$f.GetTask($name)}catch{$t=$null};if($null -ne $t){throw 'Task exists'}
$d=$s.NewTask(0);$d.Principal.UserId='user';$d.Principal.LogonType=3;$d.Principal.RunLevel=if($node -eq 'AQUA3060'){1}else{0};$d.Settings.Hidden=$true;$d.Settings.MultipleInstances=2;$d.Settings.ExecutionTimeLimit='PT8H';$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$python=if($node -eq 'AQUA3060'){'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'}else{'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'}
$drive=if($node -eq 'AQUA3060'){'E:'}else{'Y:'};$data=$drive+'\Nmsdk-AxoneTimeLearner-Data';$contract=$drive+'\Nmsdk-AxoneTimeLearner-Exchange\Control\qualified-runtime-controls-v2\'+$root+'\'+$tag
$entry=Join-Path $ctl 'qualified-control233-source-02\Run-AxoneQualifiedRuntimeGroup.py';$pointer=$data+'\Seals\qc-'+$root+'-'+$tag+'-serial-01-analysis-01\pointer.archive.json'
$wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'Wrapper exists'}
$text=@"
`$ErrorActionPreference='Stop';`$deadline=[DateTime]::UtcNow.AddHours(6)
while(`$true){
 if(Test-Path -LiteralPath '$pointer'){
  `$v=Get-Content -LiteralPath '$pointer' -Raw|ConvertFrom-Json
  if(`$v.status.analysis_complete -ne `$true){throw 'Serial reading failed; ten-worker execution is not admitted'}
  break
 }
 if([DateTime]::UtcNow -gt `$deadline){throw 'Observation deadline; do not retry models'}
 Start-Sleep -Seconds 5
}
`$p=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','$entry','--contract-directory','$contract','--phase','parallel') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false));$a=$d.Actions.Create(0);$a.Path='powershell.exe';$a.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"';$a.WorkingDirectory=$ctl
$t=$f.RegisterTaskDefinition($name,$d,2,'user',$null,3);$null=$t.Run($null);[pscustomobject]@{task=$name;state=$t.State}|ConvertTo-Json -Compress}