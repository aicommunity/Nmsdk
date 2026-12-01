[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$out="$control\all-span-waiting-cancellation-01"
if(Test-Path -LiteralPath $out){throw 'Fresh cancellation receipt required'}
$source="$control\all-span-local-sequence-01"
$state=Get-Content -LiteralPath "$source\state.json" -Raw|ConvertFrom-Json
$launch=Get-Content -LiteralPath "$source\launch.json" -Raw|ConvertFrom-Json
if($state.kind -ne 'axone_all_span_local_sequence' -or $state.root_commit -ne '1eef806cec66501e53e0e34a5c1f6d0204af1b0b' -or
    $state.finished -ne $false -or $state.process_id -ne 13512 -or $launch.process_id -ne $state.process_id){throw 'Waiting controller identity changed'}
foreach($path in @('C:\Projects\nmsdk-axone-sdks\1eef806c','C:\Projects\nmsdk-axone-builds\1eef806c-release-01',
    'E:\Nmsdk-AxoneTimeLearner-Data\Setup\prepare-1eef806c-01')){if(Test-Path -LiteralPath $path){throw 'Source/build started; do not stop this controller as an idle waiter'}}
$p=Get-CimInstance Win32_Process -Filter 'ProcessId=13512'
if(!$p -or ([DateTimeOffset]$p.CreationDate).ToUnixTimeMilliseconds() -ne 1796053479089 -or
    $p.CommandLine -notmatch ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){throw 'Waiting process handle changed'}
$body=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
if($body -cne $launch.wrapper){throw 'Waiting wrapper differs'}
$children=@(Get-CimInstance Win32_Process -Filter 'ParentProcessId=13512')
if(@($children|Where-Object {$_.Name -ne 'conhost.exe'}).Count){throw 'Waiting controller has active work descendants'}
$baseline=Get-CimInstance Win32_Process -Filter 'ProcessId=8052'
if(!$baseline -or $baseline.CommandLine -notmatch ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){throw 'Original pilot handle missing'}
$baselineBody=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
if($baselineBody -notlike '*076e0260e18ee2c1fbfcb40d5bd808868ee4ce65*'){throw 'Original pilot wrapper changed'}
New-Item -ItemType Directory -Path $out|Out-Null
$receipt=[ordered]@{kind='axone_waiting_all_span_controller_stop';schema_version=1;complete=$false;
    reason='Investigate measured local feedback identity cost before the larger execution queue';
    root_commit=$state.root_commit;stopped_process_id=$p.ProcessId;process_creation_unix_ms=([DateTimeOffset]$p.CreationDate).ToUnixTimeMilliseconds();
    source_state_preserved=$true;new_sdk_build_or_native_started=$false;original_pilot_touched=$false;
    baseline_process_id=8052;recorded_utc=[DateTime]::UtcNow.ToString('o');producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
[IO.File]::WriteAllText("$out\result.json",($receipt|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
Stop-Process -Id 13512 -Force
for($i=0;$i-lt20;$i++){if(!(Get-CimInstance Win32_Process -Filter 'ProcessId=13512')){break};Start-Sleep -Milliseconds 200}
if(Get-CimInstance Win32_Process -Filter 'ProcessId=13512'){throw 'Waiting controller has not closed'}
$remaining=Get-CimInstance Win32_Process -Filter 'ProcessId=8052'
if(!$remaining -or $remaining.CreationDate -ne $baseline.CreationDate){throw 'Original pilot handle changed during cancellation'}
$receipt.complete=$true;$receipt.finished_utc=[DateTime]::UtcNow.ToString('o')
[IO.File]::WriteAllText("$out\result.json",($receipt|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
$receipt|ConvertTo-Json -Depth 5 -Compress
