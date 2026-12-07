$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92)
$name='TimeLearnerQueue-delay-fixture-native18-ax40';foreach($t in $f.GetTasks(0)){if($t.Name -eq $name){throw 'Task already exists'}}
$d=$s.NewTask(0);$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$d.Principal.UserId=$user;$d.Principal.LogonType=2;$d.Principal.RunLevel=0
$d.Settings.Enabled=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.ExecutionTimeLimit='PT9H';$d.Settings.MultipleInstances=2
$d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
$a=$d.Actions.Create(0);$a.Path='C:\Windows\System32\cmd.exe';$a.Arguments='/d /c "C:\Projects\TimeLearnerWorker\controls\windows-delay-fixture-closed-audit-native18-queue-ax40\launch.cmd"';$a.WorkingDirectory='C:\Projects\TimeLearnerWorker'
$t=$f.RegisterTaskDefinition($name,$d,2,$user,$null,2,$null)
[IO.File]::WriteAllText('C:\Projects\TimeLearnerWorker\controls\windows-delay-fixture-closed-audit-native18-queue-ax40\task.xml',$t.Xml,[Text.UTF8Encoding]::new($false))
@{registered=$true;task=$name}|ConvertTo-Json -Compress
