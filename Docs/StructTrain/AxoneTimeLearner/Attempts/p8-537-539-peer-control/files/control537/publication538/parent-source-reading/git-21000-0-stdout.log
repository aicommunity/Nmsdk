param([Parameter(Mandatory=$true)][string]$SourceDirectory,[Parameter(Mandatory=$true)][string]$Entry,[Parameter(Mandatory=$true)][string]$TaskName,[switch]$ValidateOnly)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
if($TaskName -notmatch '^AX[0-9]+-[A-Za-z0-9-]+$' -or $Entry -notmatch '^[a-z0-9-]+\.py$'){throw 'pipeline_name'}
$source=[IO.Path]::GetFullPath($SourceDirectory)
if(!$source.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'source_scope'}
$manifest=Join-Path $source 'source.json'
if((Get-Item $manifest).Length -gt 1MB){throw 'manifest_size'}
$config=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
foreach($row in $config.files){$path=Join-Path $source $row.name;if((Get-Item $path).Length -ne $row.bytes -or (Get-FileHash $path).Hash.ToLowerInvariant() -ne $row.sha256){throw 'source_bytes'}}
$entryPath=Join-Path $control $Entry
if((Get-Item $entryPath).Length -ne $config.entry_record.bytes -or (Get-FileHash $entryPath).Hash.ToLowerInvariant() -ne $config.entry_record.sha256){throw 'entry_bytes'}
if($env:COMPUTERNAME -eq 'AQUA3060'){$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$level=1}
elseif($env:COMPUTERNAME -in @('MINIPC','RYZEN7-5825U')){$python='C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe';$level=0}
else{throw 'pipeline_node'}
$wrapper=Join-Path $control ($TaskName+'.ps1')
if((Test-Path $wrapper) -or (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue)){throw 'fresh_task'}
$text=@'
$ErrorActionPreference='Stop'
$process=Start-Process -FilePath '{0}' -ArgumentList @('-I','-S','-B','{1}') -WorkingDirectory '{2}' -WindowStyle Hidden -PassThru -RedirectStandardOutput '{3}' -RedirectStandardError '{4}'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){{throw 'pipeline_wrapper_exit_unknown'}}
exit $code
'@ -f $python,$entryPath,$control,(Join-Path $control ($TaskName+'.stdout.log')),(Join-Path $control ($TaskName+'.stderr.log'))
$tokens=$null;$errors=$null;$null=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'formatted_wrapper_syntax'}
if($ValidateOnly){[ordered]@{complete=$true;formatted_wrapper_parser_errors=$errors.Count;task_registered=$false}|ConvertTo-Json -Compress;exit 0}
[IO.File]::WriteAllText($wrapper,$text,[Text.UTF8Encoding]::new($false))
$service=New-Object -ComObject 'Schedule.Service';$service.Connect();$folder=$service.GetFolder('\')
$definition=$service.NewTask(0);$definition.Principal.UserId='user';$definition.Principal.LogonType=3;$definition.Principal.RunLevel=$level
$definition.Settings.Hidden=$true;$definition.Settings.MultipleInstances=2;$definition.Settings.ExecutionTimeLimit='PT0S'
$definition.Settings.DisallowStartIfOnBatteries=$false;$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0);$action.Path='powershell.exe';$action.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+$wrapper+'"';$action.WorkingDirectory=$control
$registered=$folder.RegisterTaskDefinition($TaskName,$definition,2,'user',$null,3);$null=$registered.Run($null)
[ordered]@{task=$TaskName;state=$registered.State;producer_root=$config.root_commit;models_executed_by_registrar=$false}|ConvertTo-Json -Compress
