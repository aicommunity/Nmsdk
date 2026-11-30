[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\axone-only-scope-cancellation-01"
if(Test-Path -LiteralPath $output){throw 'New cancellation namespace required'}
$state=Get-Content -LiteralPath "$control\post-foundation-sequence-02\state.json" -Raw|ConvertFrom-Json
$local=@($state.stages|Where-Object {$_.id -eq 'local-m4'});$deferred=@($state.stages|Where-Object {$_.id -eq 'dendritic-policy'})
if($state.process_id -ne 3164 -or $local.Count -ne 1 -or !$local[0].finished_utc -or
   $deferred.Count -ne 1 -or $deferred[0].root_commit -ne '8bc08af90c0339d3c346f2f76152feaca9ff3eb3'){
    throw 'Expected completed P5 controller and deferred build stage required'
}
$native=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe'"|Where-Object {$_.CommandLine -match 'nmsdk-axone'}
if($native){throw 'A scientific native process is active; this build-only cancellation cannot stop it'}
$owner=Get-CimInstance Win32_Process -Filter 'ProcessId=3164'
if(!$owner -or $owner.Name -ne 'powershell.exe'){throw 'Expected queue owner missing'}
$match=[regex]::Match($owner.CommandLine,'-EncodedCommand\s+([A-Za-z0-9+/=]+)')
if(!$match.Success -or [Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($match.Groups[1].Value)) -notmatch 'Run-Server15PostFoundation-db9baee0-v1\.ps1'){
    throw 'Queue process identity changed'
}
New-Item -ItemType Directory -Path $output|Out-Null
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\cancellation-producer.ps1"
Copy-Item -LiteralPath "$control\post-foundation-sequence-02\state.json" -Destination "$output\post-foundation-state-before.json"
$receipt=[ordered]@{kind='axone_only_scope_cancellation';schema_version=1;finished=$false;complete=$false;
    started_utc=[DateTime]::UtcNow.ToString('o');reason='User deferred dendritic training and cross-method comparisons until both independent plans are complete';
    p5_controller_already_finished=$true;scientific_native_processes_active_before=0;stopped=@();
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
try {
    $all=@(Get-CimInstance Win32_Process);$selected=@($owner);$ids=@(3164)
    do{$added=@($all|Where-Object {$_.ParentProcessId -in $ids -and $_.ProcessId -notin $ids});$selected+=$added;$ids+=@($added.ProcessId)}while($added.Count)
    foreach($item in $selected){
        $current=Get-CimInstance Win32_Process -Filter "ProcessId=$($item.ProcessId)"
        if($current -and $current.CreationDate -eq $item.CreationDate){Stop-Process -Id $current.ProcessId -Force -ErrorAction Stop
            $receipt.stopped+=@{pid=$item.ProcessId;parent=$item.ParentProcessId;name=$item.Name;creation_utc=$item.CreationDate.ToUniversalTime().ToString('o')}}
    }
    foreach($entry in @(@{name='main-followup-admission-sequence';pid=1900},@{name='main-axone-admission-sequence';pid=16520})){
        $path="$control\$($entry.name)-02\state.json";$before=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
        if($before.process_id -ne $entry.pid -or $before.native_controller_started -eq $true){throw 'Waiting controller started unexpected native work'}
        Copy-Item -LiteralPath $path -Destination "$output\$($entry.name)-state-before.json"
        $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($entry.pid)"
        if($process){if($process.Name -ne 'powershell.exe'){throw 'Waiting PID identity changed'};Stop-Process -Id $process.ProcessId -Force
            $receipt.stopped+=@{pid=$process.ProcessId;name=$process.Name;creation_utc=$process.CreationDate.ToUniversalTime().ToString('o')}}
    }
    $remaining=@(Get-CimInstance Win32_Process|Where-Object {$_.ProcessId -in $ids -or
        ($_.CommandLine -match 'nmsdk-axone' -and $_.CommandLine -match '8bc08af9' -and $_.Name -in @('ninja.exe','cl.exe','link.exe','cmake.exe','Test_PulseLib_StorageComponents.exe'))})
    if($remaining.Count){throw 'Owned deferred build processes remain; inspect without restarting'}
    $receipt.complete=$true;$receipt.status='deferred_dendritic_build_and_idle_dependents_stopped'
}catch{$receipt.error=$_.Exception.Message;$receipt.status='requires_inspection_no_retry'}
finally{$receipt.finished=$true;$receipt.finished_utc=[DateTime]::UtcNow.ToString('o');[IO.File]::WriteAllText("$output\result.json",($receipt|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
[pscustomobject]$receipt|Select-Object status,complete,error,@{n='stopped_processes';e={$_.stopped.Count}}|ConvertTo-Json -Compress
if(!$receipt.complete){exit 1}
