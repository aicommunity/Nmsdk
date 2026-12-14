param([switch]$InsideTask)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$own=Join-Path $control 'queue-resume339-source-01'
$review=Join-Path $control 'queue-resume339-n14-01'
$output=Join-Path $control 'peer-main-queue236-node-n14-02'
$task='AX339-Qualified-Queue-Resume-n14-01'
$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
$old=Join-Path $control 'peer-main-queue236-source-01'
function Read-Ax339Small([string]$path){
    $item=Get-Item -LiteralPath $path
    if($item.Length -gt 1MB){throw 'metadata_size_limit'}
    return ([IO.File]::ReadAllText($item.FullName)|ConvertFrom-Json)
}
function Get-Ax339Record([string]$path){
    $item=Get-Item -LiteralPath $path
    if($item.Length -gt 1MB){throw 'record_size_limit'}
    return [ordered]@{bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
function Assert-Ax339Record([string]$path,[string]$hash){
    $record=Get-Ax339Record $path
    if($record.sha256 -ne $hash){throw ('unexpected_record: '+$path)}
    return $record
}
if($env:COMPUTERNAME -ne 'RYZEN7-5825U'){throw 'node14_only'}
$config=Read-Ax339Small (Join-Path $own 'source.json')
foreach($file in $config.files){$null=Assert-Ax339Record (Join-Path $own $file.name) $file.sha256}
if(!(Test-Path -LiteralPath $python)){throw 'python_missing'}
if(!$InsideTask){
    if((Test-Path -LiteralPath $review) -or (Test-Path -LiteralPath $output)){throw 'fresh_output_required'}
    $tokens=$null;$errors=$null
    $null=[Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'powershell_parse'}
    $service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
    try{$existing=$folder.GetTask($task)}catch{$existing=$null}
    if($null -ne $existing){throw 'task_exists'}
    $definition=$service.NewTask(0)
    $definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=0
    $definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2
    $definition.Settings.ExecutionTimeLimit='PT0S'
    $definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
    $action=$definition.Actions.Create(0);$action.Path='powershell.exe'
    $action.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$PSCommandPath+'" -InsideTask'
    $action.WorkingDirectory=$control
    $registered=$folder.RegisterTaskDefinition($task,$definition,2,'user',$null,3)
    $null=$registered.Run($null)
    [ordered]@{task=$task;state=$registered.State;fresh_output=$output;source_commit=$config.producer_root_commit}|ConvertTo-Json -Compress
    exit 0
}
if((Test-Path -LiteralPath $review) -or (Test-Path -LiteralPath $output)){throw 'fresh_actual_output_required'}
$null=New-Item -ItemType Directory -Path $review
$state=[ordered]@{kind='axone_qualified_node14_queue_resumption339';finished=$false;complete=$false;models_executed_by_wrapper=$false;source_commit=$config.producer_root_commit;config_bin_commit=$config.config_bin_commit;old_claims=@()}
function Save-Ax339State{
    [IO.File]::WriteAllText((Join-Path $review 'result.json'),($state|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
}
Save-Ax339State
try{
    $oldTask=Get-ScheduledTask -TaskName 'AX236-Queue-Node-n14-01'
    if([string]$oldTask.State -eq 'Running'){throw 'old_poller_running'}
    $state.old_manifest=Assert-Ax339Record (Join-Path $old 'source.json') 'bf7b7998692c15e56db4b2dfe2efe50db8280ea4f01f466f8411dbf7504d55c5'
    $oldConfig=Read-Ax339Small (Join-Path $old 'source.json')
    if($oldConfig.producer_source_commit -ne '174170e8c61427766897a4c3b658dc0b8ef3a3a1' -or @($oldConfig.files).Count -ne 5){throw 'old_qualified_source'}
    foreach($file in $oldConfig.files){$null=Assert-Ax339Record (Join-Path $old $file.name) $file.sha256}
    $state.old_entry=Assert-Ax339Record (Join-Path $old 'Run-AxonePeerMainQueueNode.py') 'a8e8735e994998bf4e9b2243aacc25c8fb343889c6861af689fb71bf20c16838'
    $state.recovery_owner=Assert-Ax339Record (Join-Path $control 'retained-g09-consolidation338-owner-01\result.json') 'c8fd79941700af8ee501130fa80fdb2d3478da254aa2d0b087101e15f353a72c'
    $state.recovery_proof=Assert-Ax339Record (Join-Path $control 'retained-g09-consolidation338-01\verification.json') '02ac48b4accd998d035fc47a8e94f54a647aae74c73921593b1da910e34e74a5'
    $central='Y:\Nmsdk-AxoneTimeLearner-Data'
    $state.central_group=Assert-Ax339Record (Join-Path $central 'Experiments\peer-main-b80d969b-g09-n14-01\result.json') '3415338aff3aff9ade7008b4cd6aaba25f0b63432bd8fa84f00f32e5b9b864dc'
    $state.central_recovery=Assert-Ax339Record (Join-Path $central 'Experiments\peer-main-b80d969b-g09-n14-01\metadata-recovery338.json') '4f059dd7cfd47b8622b41abbf1c3cabe50f32189c7160e5bdb6155ef8da4f66c'
    $state.transport_release=Assert-Ax339Record (Join-Path $own 'g09-transport-complete.json') 'bec6ffd2c9efe40fe2c6f102b0bd2a93107811611eb6ff84f257b6e6fadd07fd'
    $claims=Join-Path $control 'main-peer-queue-executions-v1'
    $expected=@('peer-main-b80d969b-g04-n14-01.json','peer-main-b80d969b-g07-n14-01.json','peer-main-b80d969b-g09-n14-01.json')
    $actual=@(Get-ChildItem -LiteralPath $claims -File)
    if(@($actual).Count -ne 3 -or @(Compare-Object @($actual.Name|Sort-Object) @($expected|Sort-Object)).Count){throw 'unexpected_old_claim_set'}
    foreach($claim in $actual){
        $previous=Read-Ax339Small $claim.FullName
        $previousOutput=[IO.Path]::GetFullPath([string]$previous.output)
        $prefix=Join-Path $control 'peer-main-queue236-node-n14-01\'
        if($previous.execution_node -ne 'RYZEN7-5825U' -or ($previous.group_name+'.json') -ne $claim.Name -or !$previousOutput.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'claim_identity_or_output'}
        $closedPath=Join-Path $previousOutput 'result.json';$closed=Read-Ax339Small $closedPath
        if($closed.finished -ne $true -or $closed.group_exit_observed -ne $true){throw 'old_claim_not_closed'}
        $state.old_claims+=,[ordered]@{name=$claim.Name;record=(Get-Ax339Record $claim.FullName);closed_record=(Get-Ax339Record $closedPath);finished=$closed.finished;group_exit_observed=$closed.group_exit_observed;original_returncode=$closed.returncode}
    }
    $previousPoller=Read-Ax339Small (Join-Path $control 'peer-main-queue236-node-n14-01\result.json')
    if($previousPoller.finished -ne $true){throw 'old_poller_not_finished'}
    $state.preflight_complete=$true;$state.phase='starting_unchanged_qualified_poller';Save-Ax339State
    $entry=Join-Path $old 'Run-AxonePeerMainQueueNode.py'
    $process=Start-Process -FilePath $python -ArgumentList @('-I','-S','-B',$entry,'--output',$output) -WorkingDirectory $control -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $review 'poller.stdout.log') -RedirectStandardError (Join-Path $review 'poller.stderr.log')
    $state.pid=$process.Id;$state.creation_filetime=$process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
    $state.arguments=@($python,'-I','-S','-B',$entry,'--output',$output)
    $state.phase='qualified_poller_running';Save-Ax339State
    foreach($claim in $state.old_claims){$null=Assert-Ax339Record (Join-Path $claims $claim.name) $claim.record.sha256}
    $process.WaitForExit();$process.Refresh()
    $state.poller_exitcode=$process.ExitCode;$state.exit_filetime=$process.ExitTime.ToUniversalTime().ToFileTimeUtc().ToString()
    $state.complete=($process.ExitCode -eq 0);$state.phase='qualified_poller_closed'
}catch{
    $state.error=$_.Exception.ToString();$state.finished=$true;Save-Ax339State;exit 1
}
$state.finished=$true;Save-Ax339State
if($state.complete){exit 0}else{exit 1}
