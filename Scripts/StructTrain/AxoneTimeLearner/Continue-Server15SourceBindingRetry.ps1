[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
# Historical v4 continuation. Its actual run was cancelled before compilation.
# New source revisions use their own current validation controller directly.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if($RootCommit -ne 'a6c55b749340323d4fc6ada3cd3a657715c42a16'){throw 'This historical continuation only describes the cancelled v4 attempt'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$controller="$control\Validate-Server15SourceBindingIntegration-v4.ps1"
if((Get-FileHash -LiteralPath $controller).Hash -ne '137F840BCAFA7A574131FEA3618C89134715B21109B2CE9844805776B5856CEB'){throw 'Retry controller changed'}
$queue="$data\Setup\passive-transfer-figures-after-binding-03"
$invocation=Get-Content "$queue\invocation.json" -Raw | ConvertFrom-Json
if($invocation.kind -ne 'passive_transfer_figure_continuation' -or $invocation.pid -ne 16692 -or
   $invocation.producer_sha256 -ne 'bb79efd2ac4d8cd94c3db7fcd43150409dcd10b98ac1e6a447c8b632c50e8119'){throw 'Unexpected preceding queue'}
$worker=Get-CimInstance Win32_Process -Filter 'ProcessId=16692'
if($worker){
    $started=[DateTimeOffset]::Parse($invocation.started_utc).UtcDateTime
    $created=$worker.CreationDate.ToUniversalTime()
    if($worker.Name -ne 'powershell.exe' -or $created -gt $started -or
       ($started-$created).TotalSeconds -gt 60){throw 'Queue PID identity differs from its invocation'}
    if($worker.CommandLine -notmatch '-EncodedCommand\s+([A-Za-z0-9+/=]+)'){throw 'Queue command unavailable'}
    $decoded=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
    if(!$decoded.Contains('Continue-Server15PassiveTransferFigures-v2.ps1')){throw 'Queue PID has another command'}
}
$evidence="$data\Setup\source-binding-after-figures-$($RootCommit.Substring(0,8))-01"
if(Test-Path -LiteralPath $evidence){throw 'Fresh retry evidence required'}
$null=New-Item -ItemType Directory -Path $evidence
$state=[ordered]@{kind='source_binding_serialized_retry';schema_version=1;complete=$false;root_commit=$RootCommit;
    started_utc=[DateTime]::UtcNow.ToString('o');pid=$PID;previous_queue_pid=16692;
    bound_created_utc=if($worker){$worker.CreationDate.ToUniversalTime().ToString('o')}else{$null};
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    controller_sha256=(Get-FileHash -LiteralPath $controller).Hash.ToLowerInvariant();
    previous_native_acceptance_claimed=$false;visual_review_complete=$false}
$utf8=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText("$evidence\invocation.json",($state|ConvertTo-Json -Depth 8),$utf8)
Copy-Item -LiteralPath $PSCommandPath -Destination "$evidence\controller.ps1"
try{
    $deadline=[DateTime]::UtcNow.AddHours(4)
    while($worker){
        $current=Get-CimInstance Win32_Process -Filter 'ProcessId=16692'
        if(!$current -or $current.CreationDate -ne $worker.CreationDate){break}
        if($current.CommandLine -ne $worker.CommandLine){throw 'Bound queue command changed'}
        if([DateTime]::UtcNow -ge $deadline){throw 'Queue did not close within four hours'}
        Start-Sleep -Seconds 10
    }
    $terminal=Get-Content "$queue\result.json" -Raw | ConvertFrom-Json
    if($terminal.kind -ne $invocation.kind -or $terminal.producer_sha256 -ne $invocation.producer_sha256 -or
       $terminal.pid -ne $invocation.pid -or !$terminal.finished_utc){throw 'A terminal preceding queue record is required'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='python.exe'" | Where-Object {$_.CommandLine -and
        (($_.Name -in @('Test_PulseLib_StorageComponents.exe','ninja.exe','cl.exe','link.exe') -and $_.CommandLine -match 'nmsdk-axone') -or
         ($_.Name -eq 'python.exe' -and $_.CommandLine -match 'Plot-Server15PassiveTransfer'))}
    if($active){throw 'A native/build/renderer process remains; retry did not start'}
    $state.previous_render_completed=$terminal.complete
    $state.validation_started_utc=[DateTime]::UtcNow.ToString('o')
    $env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
    & $controller -RootCommit $RootCommit -SealSha256 '6fa8c63a6573d21e04c333fe29ac1402fa7dd9b82a6c1e56c90f6fb08b71a399'
    if(!$?){throw 'Source-binding v4 validation failed'}
    $state.complete=$true
}catch{$state.error=$_.Exception.Message}
finally{
    $state.finished_utc=[DateTime]::UtcNow.ToString('o')
    [IO.File]::WriteAllText("$evidence\result.json",($state|ConvertTo-Json -Depth 8),$utf8)
}
if(!$state.complete){throw $state.error}
