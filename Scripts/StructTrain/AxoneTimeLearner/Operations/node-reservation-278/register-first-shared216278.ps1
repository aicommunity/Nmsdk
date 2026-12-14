$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'wrong_host'}
$ctl='C:\Projects\nmsdk-axone-control'
$name='AX278-First-Shared216-n15-01'
$entry=Join-Path $ctl 'node-reservation278-source-01\run-first-shared216278.py'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$wrapper=Join-Path $ctl ($name+'.ps1')
$service=New-Object -ComObject 'Schedule.Service'
$service.Connect()
$folder=$service.GetFolder('\')
try{$existing=$folder.GetTask($name)}catch{$existing=$null}
if($existing -or (Test-Path -LiteralPath $wrapper) -or (Test-Path -LiteralPath (Join-Path $ctl 'shared216278-native-owner-01'))){throw 'first_attempt_already_registered_do_not_repeat'}
$body=@"
`$ErrorActionPreference='Stop'
`$p=Start-Process -FilePath '$python' -ArgumentList @('-I','-S','-B','"$entry"') -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log'
exit `$p.ExitCode
"@
[IO.File]::WriteAllText($wrapper,$body,(New-Object Text.UTF8Encoding($false)))
$definition=$service.NewTask(0)
$definition.RegistrationInfo.Description='AX278: original idle n15 lock, await original175/195, first full216, resume unchanged scientific poller; no old-model replay'
$definition.Principal.UserId=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$definition.Principal.LogonType=3
$definition.Principal.RunLevel=1
$definition.Settings.Enabled=$true
$definition.Settings.Hidden=$true
$definition.Settings.ExecutionTimeLimit='PT96H'
$definition.Settings.DisallowStartIfOnBatteries=$false
$definition.Settings.StopIfGoingOnBatteries=$false
$definition.Settings.MultipleInstances=2
$action=$definition.Actions.Create(0)
$action.Path='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
$registered=$folder.RegisterTaskDefinition($name,$definition,2,$null,$null,3,$null)
$instance=$registered.Run($null)
[pscustomobject]@{task=$name;state=[int]$registered.State;instance=$instance.InstanceGuid;entry=$entry;execution_time_limit='PT96H'}|ConvertTo-Json -Compress
