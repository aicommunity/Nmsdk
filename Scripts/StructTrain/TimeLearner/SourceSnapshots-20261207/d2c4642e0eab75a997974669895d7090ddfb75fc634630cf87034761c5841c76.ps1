[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new()
$service=New-Object -ComObject Schedule.Service
$service.Connect()
$folder=$service.GetFolder('\')
$name='TimeLearner-ClassicCount8-FourthPrimary-fr623'
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing){throw 'Task exists; refusing overwrite'}
$task=$service.NewTask(0)
$task.Principal.UserId=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$task.Principal.LogonType=3
$task.Principal.RunLevel=0
$task.Settings.Hidden=$true
$task.Settings.DisallowStartIfOnBatteries=$false
$task.Settings.StopIfGoingOnBatteries=$false
$task.Settings.ExecutionTimeLimit='PT3H'
$action=$task.Actions.Create(0)
$action.Path='C:/Python313/pythonw.exe'
$action.Arguments='-B -X utf8 "D:\Projects\TimeLearnerWorker\controls\classic-count8-fourth-pulse-primary-fr623\launcher.py"'
$action.WorkingDirectory='D:\Projects\TimeLearnerWorker\controls\classic-count8-fourth-pulse-primary-fr623'
$registered=$folder.RegisterTaskDefinition($name,$task,2,$task.Principal.UserId,$null,3)
$running=$registered.Run($null)
@{task=$name;instance=$running.InstanceGuid;state=$running.State;user=$task.Principal.UserId;interactive_token=$true;hidden_pythonw=$true}|ConvertTo-Json -Compress
