$ErrorActionPreference='Stop'
$base='D:\Projects\TimeLearnerWorker'
$name='TimeLearner-Win14-q3-followups-primary-fr207'
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$scheduler=New-Object -ComObject Schedule.Service
$scheduler.Connect();$folder=$scheduler.GetFolder('\')
$definition=$scheduler.NewTask(0)
$definition.RegistrationInfo.Description='Archive closed epoch22 repeat and frozen new-foil/third-pulse studies; no native experiment.'
$definition.Principal.UserId=$user;$definition.Principal.LogonType=2;$definition.Principal.RunLevel=0
$definition.Settings.Enabled=$true;$definition.Settings.AllowDemandStart=$true;$definition.Settings.ExecutionTimeLimit='PT2H';$definition.Settings.MultipleInstances=2
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0)
$action.Path='C:\Python313\python.exe'
$action.Arguments='-B -X utf8 "'+$base+'\controls\win14-q3-followups-primary-fr207\producer.py"'
$action.WorkingDirectory=$base
$registered=$folder.RegisterTaskDefinition($name,$definition,2,$user,$null,2,$null)
$instance=$registered.Run($null)
@{dispatched=$true;task=$name;instance=$instance.InstanceGuid;original_GCC_DATA2_DATA3=$true;new_Train=$false}|ConvertTo-Json -Compress
