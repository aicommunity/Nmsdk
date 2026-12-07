$ErrorActionPreference='Stop'
$s=New-Object -ComObject Schedule.Service
$s.Connect()
$f=$s.GetFolder('\')
$name='TimeLearner-win8-classic20k-actual-recognition-fr1660'
$existing=$null
try { $existing=$f.GetTask($name) } catch { }
if($existing) { throw 'Followup task already exists' }
$parent=$f.GetTask('TimeLearner-Win8-Cold-frequency-envelope-v2-fr1621')
$who=$parent.Definition.Principal.UserId
if(-not $who) { throw 'Actual parent task user missing' }
$d=$s.NewTask(0)
$d.RegistrationInfo.Description='Bounded postprocessing of one actual closed Classic20k Train; native Test waits exact original matrix owner.'
$d.Principal.UserId=$who
$d.Principal.LogonType=3
$d.Principal.RunLevel=0
$d.Settings.Enabled=$true
$d.Settings.AllowDemandStart=$true
$d.Settings.DisallowStartIfOnBatteries=$false
$d.Settings.StopIfGoingOnBatteries=$false
$d.Settings.MultipleInstances=2
$d.Settings.Hidden=$true
$d.Settings.ExecutionTimeLimit='P5D'
$a=$d.Actions.Create(0)
$a.Path='C:\Python313\pythonw.exe'
$a.Arguments='-B -X utf8 "D:\Projects\TimeLearnerWorker\controls\win8-classic20k-actual-recognition-fr1660\bootstrap.py"'
$a.WorkingDirectory='D:\Projects\TimeLearnerWorker\controls\win8-classic20k-actual-recognition-fr1660'
$task=$f.RegisterTaskDefinition($name,$d,2,$who,$null,3)
$instance=$task.Run($null)
@{Name=$name;State=$task.State;InstanceGuid=$instance.InstanceGuid;User=$who;ExistingParentTaskChanged=$false}|ConvertTo-Json -Compress
