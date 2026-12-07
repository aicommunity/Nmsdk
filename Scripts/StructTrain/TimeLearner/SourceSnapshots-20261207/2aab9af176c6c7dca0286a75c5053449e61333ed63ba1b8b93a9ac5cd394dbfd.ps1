$ErrorActionPreference='Stop'
$base='C:\Projects\TimeLearnerWorker'
$name='TimeLearner-GNU-sequential-import-fr192'
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$scheduler=New-Object -ComObject Schedule.Service
$scheduler.Connect();$folder=$scheduler.GetFolder('\')
$definition=$scheduler.NewTask(0)
$definition.RegistrationInfo.Description='Direct original GCC DATA2 and DATA3 into MSVC after verified SDK native gates; no Train or threshold selection.'
$definition.Principal.UserId=$user;$definition.Principal.LogonType=2;$definition.Principal.RunLevel=0
$definition.Settings.Enabled=$true;$definition.Settings.AllowDemandStart=$true;$definition.Settings.ExecutionTimeLimit='PT9H';$definition.Settings.MultipleInstances=2
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0)
$action.Path=$base+'\downloads\tools\python\python-3.14.2-x64-1\python.exe'
$action.Arguments='-B -X utf8 "'+$base+'\controls\GNU-sequential-import-fr192.py"'
$action.WorkingDirectory=$base
$registered=$folder.RegisterTaskDefinition($name,$definition,2,$user,$null,2,$null)
$instance=$registered.Run($null)
@{dispatched=$true;task=$name;instance=$instance.InstanceGuid;original_GCC_DATA2_DATA3=$true;new_Train=$false}|ConvertTo-Json -Compress
