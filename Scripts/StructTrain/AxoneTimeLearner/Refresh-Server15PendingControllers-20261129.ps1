# One-use recovery of still-waiting controllers; never stop a model or a build.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$taskStopped=@()
$taskExpected=@(
@{pid=13820;created='2026-11-29T05:56:21.7825470Z';name='Validate-Server15NetworkArchive-v2.ps1';last='& $path -RootCommit 46061b52a01e07adaad22ebb1b203e38418ddbee'},
@{pid=13876;created='2026-11-29T05:56:21.7027350Z';name='Analyze-Server15NetworkArchiveWhenSealed-v2.ps1';last='& $path -GateId ''network-archive-full-46061b52-01'''},
@{pid=16588;created='2026-11-29T08:22:39.7055800Z';name='Validate-Server15ThresholdCalibration-v1.ps1';last='& $file -RootCommit ''4df231cb856f7de62eca91e1dd766c8bf4140102'''})
$taskRecordPath="$data\ControllerRecoveries\pending-controllers-refresh-01.json"
if(Test-Path -LiteralPath $taskRecordPath){throw 'Fresh pending controller record required'}
if((Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-sdks\46061b52') -or (Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-builds\46061b52-release-01') -or
   (Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-sdks\4df231cb') -or (Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-builds\4df231cb-release-01') -or
   (Test-Path -LiteralPath "$data\Seals\uniform-node-profile-full-ec479435-01-analysis-01\pointer.archive.json") -or
   (Test-Path -LiteralPath "$data\Seals\learned-readout-full-c0b02ce9-01-analysis-01\pointer.archive.json")){throw 'Queues may have advanced; do not stop them'}
foreach($taskItem in $taskExpected){
    $taskProc=Get-CimInstance Win32_Process -Filter ('ProcessId='+$taskItem.pid)
    if(!$taskProc -or $taskProc.CreationDate.ToUniversalTime().ToString('o') -ne $taskItem.created -or
       $taskProc.CommandLine -notmatch '-EncodedCommand\s+([A-Za-z0-9+/=]+)'){throw 'Pending process identity changed'}
    $taskDecoded=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
    $taskLines=@($taskDecoded -split '\r?\n'|ForEach-Object{$_.Trim()}|Where-Object{$_})
    if($taskLines[-1] -cne $taskItem.last -or !$taskDecoded.Contains($taskItem.name)){throw 'Pending command changed'}
    if(@(Get-CimInstance Win32_Process -Filter ('ParentProcessId='+$taskItem.pid)).Count){throw 'Pending controller has an active child'}
}
$taskController='C:\Projects\nmsdk-axone-control\Validate-Server15ThresholdCalibration-v2.ps1';$taskTokens=$null;$taskErrors=$null
$null=[System.Management.Automation.Language.Parser]::ParseFile($taskController,[ref]$taskTokens,[ref]$taskErrors)
if($taskErrors.Count -or (Get-FileHash -LiteralPath $taskController).Hash -ne 'BE2A51533EE79BD76CA5DE80E59B3BEF6AADF765B091C9420C2FBDE7D32D18B8'){
    throw 'Corrected threshold controller invalid'
}
foreach($taskItem in $taskExpected){Stop-Process -Id $taskItem.pid -ErrorAction Stop;$taskStopped+=$taskItem}
$taskRecord=[ordered]@{kind='axone_pending_controllers_refreshed';schema_version=1;utc=[DateTime]::UtcNow.ToString('o');
    controllers=$taskStopped;native_model_stopped=$false;sdk_or_build_created=$false;
    network_reason='Refresh disconnected SSH before the prerequisite closes';
    threshold_reason='Correct two object targets to Nmsdk-PulseLib.core.dir; frozen C++ SDK remains 4df231cb';
    threshold_controller_sha256=(Get-FileHash -LiteralPath $taskController).Hash}
$taskRecord|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $taskRecordPath -Encoding UTF8
$taskRecord|ConvertTo-Json -Depth 8 -Compress
