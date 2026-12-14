Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
foreach($item in @(@('AX263-Build-Private-Peer-SDK261-02','resume-private-peer261-after-memory.py'),@('AX263-Observe-Private-Peer-SDK261-02','observe-private-peer261-build02.py'))){
    $name=$item[0];$entry=$item[1]
    try{$existing=$folder.GetTask($name)}catch{$existing=$null}
    if($null -ne $existing){throw 'own_task_already_exists'}
    $wrapper=Join-Path $ctl ($name+'.ps1');if(Test-Path -LiteralPath $wrapper){throw 'own_wrapper_already_exists'}
    $text=@"
`$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','$ctl\$entry') -RedirectStandardOutput '$ctl\$name.stdout.log' -RedirectStandardError '$ctl\$name.stderr.log' -WindowStyle Hidden -PassThru -Wait
exit `$process.ExitCode
"@
    [IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
    $definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=1
    $definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT0S'
    $definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
    $action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.WorkingDirectory=$ctl
    $action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$wrapper+'"'
    $task=$folder.RegisterTaskDefinition($name,$definition,2,'user',$null,3);$null=$task.Run($null)
    [pscustomobject]@{task=$name;state=$task.State;execution_time_limit='PT0S'}|ConvertTo-Json -Compress
    if($name -eq 'AX263-Build-Private-Peer-SDK261-02'){
        $deadline=[DateTime]::UtcNow.AddSeconds(25)
        while(-not(Test-Path -LiteralPath ($ctl+'\private-peer-sdk261-build-owner-02\result.json'))){
            if([DateTime]::UtcNow -gt $deadline){throw 'own_owner_did_not_appear'};Start-Sleep -Milliseconds 250
        }
    }
}
