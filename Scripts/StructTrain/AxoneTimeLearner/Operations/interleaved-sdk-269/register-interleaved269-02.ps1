Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
foreach($pair in @(@('AX269-Interleaved-SDK-n15-02','prepare-build-interleaved269-02.py'),@('AX269-Interleaved-Observer-n15-02','observe-interleaved269-build02.py'))){
    $name=$pair[0];$entry=$pair[1]
    try{$existing=$folder.GetTask($name)}catch{$existing=$null}
    if($null -ne $existing){throw 'fresh_task_required'}
    $wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'fresh_wrapper_required'}
    $text=@"
`$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\$entry') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$process.ExitCode
"@
    [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
    $definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
    $definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT72H'
    $definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
    $action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
    $action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
    $task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
    [pscustomobject]@{task=$name;state=$task.State;run_level=1;execution_time_limit='PT72H'}|ConvertTo-Json -Compress
}
