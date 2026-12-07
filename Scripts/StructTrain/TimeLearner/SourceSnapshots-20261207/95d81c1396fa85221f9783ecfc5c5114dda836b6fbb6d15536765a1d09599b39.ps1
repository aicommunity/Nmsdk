[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new()
$service=New-Object -ComObject Schedule.Service
$service.Connect()
$folder=$service.GetFolder('\')
$name='TimeLearner-RuntimeExport-Win8-fr574'
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing){throw 'Task exists; refusing overwrite'}
$task=$service.NewTask(0)
$task.RegistrationInfo.Description='Read-only current Nmsdk runtime export; active Train files and processes are unchanged'
$task.Principal.UserId=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$task.Principal.LogonType=3
$task.Principal.RunLevel=0
$task.Settings.Hidden=$true
$task.Settings.DisallowStartIfOnBatteries=$false
$task.Settings.StopIfGoingOnBatteries=$false
$task.Settings.ExecutionTimeLimit='PT30M'
$action=$task.Actions.Create(0)
$action.Path='C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\pythonw.exe'
$action.Arguments='-B -X utf8 "C:\Projects\TimeLearnerWorker\controls\runtime-export-context-fr574\worker.py"'
$action.WorkingDirectory='C:\Projects\TimeLearnerWorker\controls\runtime-export-context-fr574'
$registered=$folder.RegisterTaskDefinition($name,$task,2,$task.Principal.UserId,$null,3)
$running=$registered.Run($null)
@{task=$name;instance=$running.InstanceGuid;state=$running.State;user=$task.Principal.UserId;interactive_token=$true;hidden_pythonw=$true}|ConvertTo-Json -Compress
