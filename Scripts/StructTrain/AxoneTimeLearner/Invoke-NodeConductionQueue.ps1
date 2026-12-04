[CmdletBinding()]
param(
 [string]$ControllerId='node-conduction-190-queue-02',
 [ValidateSet('p1-node-b042')][string[]]$ReviewedNegativeGroup=@()
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$PSNativeCommandUseErrorActionPreference=$true
if($ControllerId -notmatch '^node-conduction-[a-z0-9-]+$'){throw 'invalid controller namespace'}
# This workstation only routes SSH/task commands and reads compact status.
# All preparation, models, waveform analysis and SQLite access run remotely.
$remotePython='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$remoteCode=@'
import sys,os,json,subprocess
from pathlib import Path
action=sys.argv[1];controller=sys.argv[2];args=sys.argv[3:]
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
base=ctl/controller;base.mkdir(exist_ok=True)
if action=='status':
    rows=[]
    for i in range(47):
        g=f'p1-node-b{i:03}';dispatch=data/'Dispatch/P1/node-envelope-v1'/g/'group.json'
        native=data/'Experiments'/('p1-node-2afbe214-'+g+'-01')/'result.json'
        n=json.loads(native.read_bytes()) if native.exists() else None
        pointers=sorted((data/'Seals').glob(g+'-analysis-*/pointer.archive.json'))
        p=json.loads(pointers[-1].read_bytes()) if pointers else None
        output=data/'Experiments'/(g+'-analysis-01')
        rows.append(dict(id=g,index=i,prepared=dispatch.exists(),native_closed=bool(n and n['all_owned_worker_jobs_closed']),
            native_complete=bool(n and n['complete']),reader_complete=bool(p and p['status']['analysis_complete']),
            reader_negative=bool(p and not p['status']['analysis_complete']),reader_output_exists=output.exists(),
            conditions=8 if i==46 else 10))
    print('QUEUE_JSON='+json.dumps(rows));sys.exit(0)
sdk=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd')
os.environ['PATH']=str(git)+os.pathsep+os.environ.get('PATH','');sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
if action=='prepare':
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    g=args[0];own=ctl/'node-conduction-190-dispatch-01/source/Scripts/StructTrain/AxoneTimeLearner'
    with OwnedWorker(python=sys.executable,entry=own/'Prepare-Server15NodeConductionDispatch.py',
        arguments=['--producer-root','08c632e035c2945b5aa6b1d5659cd2919dae86c1','--groups',g,'--output',str(base/('dispatch-'+g))],
        output=data/'Reviews'/(controller+'-prep-'+g),memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as worker:r=worker.wait()
    (base/(g+'-preparation-worker.json')).write_text(json.dumps(r,indent=2))
    assert r['all_processes_closed'] and r['returncode']==0,r
    print('QUEUE_JSON='+json.dumps(dict(prepared=True,group=g)))
elif action=='read':
    g=args[0];entry=ctl/'Run-Server15NodeConductionReader-190-01.py'
    profile=ctl/'node-conduction-current-reader.json'
    command=[sys.executable,'-I','-S','-B',str(entry),'--groups',g,'--output',str(base/('reader-'+g))]
    if profile.exists():command+=['--reader-profile',str(profile)]
    result=subprocess.run(command)
    assert result.returncode==0,'independent reader failed; no native retry'
    print('QUEUE_JSON='+json.dumps(dict(read=True,group=g)))
else:raise RuntimeError('unknown queue action')
'@
function Invoke-Server15([string]$Action,[string]$Group=''){
 if($Action -notin @('status','prepare','read') -or ($Group -and $Group -notmatch '^p1-node-b[0-9]{3}$')){throw 'invalid remote operation'}
 $command="$remotePython -I -S -B - $Action $ControllerId"
 if($Group){$command+=' '+$Group}
 $lines=@($remoteCode | & ssh -o BatchMode=yes -o ConnectTimeout=10 user@10.245.1.15 $command)
 $markers=@($lines|Where-Object {$_ -like 'QUEUE_JSON=*'})
 if(-not $markers.Count){throw "missing remote completion for $Action $Group"}
 return ($markers[-1].Substring(11)|ConvertFrom-Json)
}
function Invoke-Node([string]$Group,[switch]$Start){
 $number=[int]$Group.Substring(9);$node=if($number%2 -eq 0){'10.245.1.8'}else{'10.245.1.14'}
 $startFlag=if($Start){'$true'}else{'$false'}
 $remote=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$g=$args[0]
'@
 # Values inserted below are validated identifiers, never arbitrary shell text.
 $remote='$g='''+$Group+''';$start='+$startFlag+@'

$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\')
$name='Nmsdk-Axone-P1-20261205-'+$g+'-01';$task=$null
try{$task=$f.GetTask($name)}catch{if($_.Exception.HResult -notin @(-2147024894,-2147024893)){throw}}
$local='C:\Projects\nmsdk-axone-staging\p1-2afbe214-'+$g
if($start){
 if($task -or (Test-Path -LiteralPath $local)){throw 'existing task/staging; no model retry'}
 $d=$s.NewTask(0);$d.RegistrationInfo.Description='AX P1 original scientific group; isolated execution'
 $d.Principal.UserId=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name;$d.Principal.LogonType=3;$d.Principal.RunLevel=0
 $d.Settings.Enabled=$true;$d.Settings.Hidden=$true;$d.Settings.AllowDemandStart=$true
 $d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 $d.Settings.ExecutionTimeLimit='PT2H';$d.Settings.MultipleInstances=2
 $a=$d.Actions.Create(0);$a.Path=Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
 $a.WorkingDirectory='C:\Projects\nmsdk-axone-control\node-conduction-190-01'
 $a.Arguments='-NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "C:\Projects\nmsdk-axone-control\node-conduction-190-01\Launch-AxoneNodeConduction.ps1" -GroupId '+$g
 $task=$f.RegisterTaskDefinition($name,$d,2,$d.Principal.UserId,$null,3);[void]$task.Run($null)
}
@{group=$g;task_exists=($null -ne $task);state=if($task){[int]$task.State}else{0};last_result=if($task){$task.LastTaskResult}else{$null};staging_exists=(Test-Path -LiteralPath $local)}|ConvertTo-Json -Compress
'@
 $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($remote))
 $options=@('-o','BatchMode=yes','-o','ConnectTimeout=10')
 if($node -eq '10.245.1.8'){$options+=@('-J','user@10.245.1.15')}
 $lines=@(& ssh @options ('user@'+$node) powershell -NoProfile -EncodedCommand $encoded)
 $jsonLines=@($lines|Where-Object {$_ -like '{*'})
 if(-not $jsonLines.Count){throw 'missing task observation'}
 return ($jsonLines[-1]|ConvertFrom-Json)
}
$lastReport=[datetime]::MinValue
while($true){
 $status=@(Invoke-Server15 'status');$accepted=@($status|Where-Object reader_complete)
 if($accepted.Count -eq 47){Write-Output 'QUEUE_COMPLETE 468 independently audited conditions';break}
 # Explicit review permits unrelated groups to continue, without accepting,
 # retrying or hiding the failed group's native execution or reader.
 $negative=@($status|Where-Object reader_negative)
 $unreviewed=@($negative|Where-Object {$_.id -notin $ReviewedNegativeGroup})
 if($unreviewed.Count){throw ('negative reader requires review: '+($unreviewed.id -join ','))}
 foreach($reviewed in $ReviewedNegativeGroup){
  $row=@($status|Where-Object id -eq $reviewed)
  if($row.Count -ne 1 -or -not $row[0].native_closed -or -not $row[0].reader_negative){
   throw 'reviewed negative group must have consolidated actual closure and a negative sealed reader'
  }
 }
 if(@($status|Where-Object {-not $_.reader_complete -and $_.id -notin $ReviewedNegativeGroup}).Count -eq 0){
  Write-Output ('QUEUE_TERMINAL_WITH_FAILURES retained='+($ReviewedNegativeGroup -join ',')+'; no failed case was retried or accepted')
  break
 }
 $changed=$false
 foreach($parity in @(0,1)){
  $pending=@($status|Where-Object {($_.index%2 -eq $parity) -and -not $_.native_closed}|Sort-Object index)
  if(-not $pending.Count){continue};$current=$pending[0]
  if(-not $current.prepared){[void](Invoke-Server15 'prepare' $current.id);$current.prepared=$true;$changed=$true}
  $task=Invoke-Node $current.id
  if(-not $task.task_exists -and -not $task.staging_exists){
   [void](Invoke-Node $current.id -Start);Write-Output ('STARTED '+$current.id);$changed=$true
  }elseif($task.task_exists -and $task.state -eq 4){
   # This live Task Scheduler handle is re-observed on every wait iteration.
  }else{
   # It can have just finished consolidation. Re-read authoritative output.
   $fresh=@(Invoke-Server15 'status')|Where-Object id -eq $current.id
   if(-not $fresh.native_closed){throw ('task terminal without consolidated closure: '+$current.id)}
  }
 }
 $ready=@($status|Where-Object {$_.native_closed -and -not $_.reader_complete -and -not $_.reader_output_exists}|Sort-Object index)
 if($ready.Count){[void](Invoke-Server15 'read' $ready[0].id);Write-Output ('AUDITED '+$ready[0].id);$changed=$true}
 if(([datetime]::Now-$lastReport).TotalSeconds -ge 30){
  $n=0;foreach($r in $accepted){$n+=$r.conditions}
  Write-Output ('PROGRESS accepted='+$n+'/468');$lastReport=[datetime]::Now
 }
 if(-not $changed){Start-Sleep -Seconds 5}
}
