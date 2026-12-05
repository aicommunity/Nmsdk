$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\');$rows=@()
foreach($name in @('AX211-Compiled-Bound-P6-Continuation-01','AX211-Main-P6-After-First-Group-01')){
    $t=$f.GetTask($name);$instances=$t.GetInstances(0)
    if($t.State -ne 3 -or $t.LastTaskResult -ne 1 -or $instances.Count -ne 0 -or $t.Definition.Triggers.Count -ne 0){throw ('Legacy task is not a closed one-shot: '+$name)}
    $rows+=[pscustomobject]@{task=$name;state=[int]$t.State;last_result=[int]$t.LastTaskResult;running_instances=[int]$instances.Count;trigger_count=[int]$t.Definition.Triggers.Count;actions=@($t.Definition.Actions|ForEach-Object {$_.Arguments})}
}
$rows|ConvertTo-Json -Depth 4 -Compress
