[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new();$ErrorActionPreference='Stop'
$base='C:\Projects\TimeLearnerWorker'
$name='TimeLearner-Classic-cap24-primary-fr650'
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$scheduler=New-Object -ComObject Schedule.Service
$scheduler.Connect();$folder=$scheduler.GetFolder('\')
$definition=$scheduler.NewTask(0)
$definition.RegistrationInfo.Description='Cold Classic Count24; same source graph, cyclic3 traversal and global limits as M40 Count8; preflight and Ns2 control before actual Train.'
$definition.Principal.UserId=$user;$definition.Principal.LogonType=2;$definition.Principal.RunLevel=0
$definition.Settings.Enabled=$true;$definition.Settings.AllowDemandStart=$true;$definition.Settings.ExecutionTimeLimit='PT2H';$definition.Settings.MultipleInstances=2
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0)
$action.Path=$base+'\downloads\tools\python\python-3.14.2-x64-1\python.exe'
$action.Arguments='-B -X utf8 "'+$base+'\controls\classic-cap24-closed-primary-fr650\worker.py"'
$action.WorkingDirectory=$base
$registered=$folder.RegisterTaskDefinition($name,$definition,2,$user,$null,2,$null)
$instance=$registered.Run($null)
@{dispatched=$true;task=$name;instance=$instance.InstanceGuid;Classic_Count24_archive=$true;new_Train=$false}|ConvertTo-Json -Compress
