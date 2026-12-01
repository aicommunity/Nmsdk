[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control\arbor-foundations-admission-01'
$receipt="$control\cancellation-01.json"
if(Test-Path -LiteralPath $receipt){throw 'Cancellation already recorded; do not repeat'}
$launch=Get-Content -LiteralPath "$control\launch.json" -Raw|ConvertFrom-Json
$state=Get-Content -LiteralPath "$control\state.json" -Raw|ConvertFrom-Json
if($launch.process_id -ne 17164 -or $launch.root_commit -ne '0b719d3379e46d67cc0f9f3b91628060b4607401' -or
    $state.process_id -ne $launch.process_id -or $state.root_commit -ne $launch.root_commit -or $state.finished -ne $false -or $state.complete -ne $false){throw 'Only the unchanged pending 77-case waiter may be stopped'}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($launch.process_id)"
if(!$process -or $process.CreationDate.ToUniversalTime() -ne [DateTime]::Parse($launch.process_creation_utc).ToUniversalTime() -or
    $process.CommandLine -notmatch ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){throw 'Exact waiter handle not verified'}
$body=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
if($body -cne $launch.wrapper){throw 'Waiter wrapper changed'}
$parent=Get-CimInstance Win32_Process -Filter 'ProcessId=3292'
if(!$parent -or $parent.CreationDate.ToUniversalTime() -ne [DateTime]::Parse('2026-11-30T18:39:53.1291580Z').ToUniversalTime()){throw 'Expected still-live long-stream predecessor required'}
$training=Get-CimInstance Win32_Process -Filter 'ProcessId=3700'
$trainingLaunch=Get-Content -LiteralPath 'C:\Projects\nmsdk-axone-control\all-span-local-sequence-02\launch.json' -Raw|ConvertFrom-Json
if($trainingLaunch.process_id -ne 3700 -or $trainingLaunch.root_commit -ne '0a8795faaffcb0b01921334ae2c899b70ce8da05' -or
    !$training -or $training.CreationDate.ToUniversalTime() -ne [DateTime]::Parse($trainingLaunch.process_creation_utc).ToUniversalTime()){
    throw 'Original P5 sequence must still be live; otherwise re-audit admission before cancellation'
}
$paths=@('C:\Projects\nmsdk-axone-sdks\0b719d33','C:\Projects\nmsdk-axone-builds\0b719d33-release-01',
    'E:\Nmsdk-AxoneTimeLearner-Data\Runtime\0b719d33-release-01',
    'E:\Nmsdk-AxoneTimeLearner-Data\Setup\prepare-0b719d33-01','E:\Nmsdk-AxoneTimeLearner-Data\Builds\build-0b719d33-01',
    'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\arbor-foundations-full-0b719d33-01')
foreach($path in $paths){if(Test-Path -LiteralPath $path){throw 'Build/model has started; cancellation not permitted'}}
$consoleHosts=@()
foreach($child in @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($launch.process_id)")){
    if($child.Name -ine 'conhost.exe' -or $child.ExecutablePath -ine "$env:SystemRoot\System32\conhost.exe" -or
        $child.CommandLine -ine '\??\C:\Windows\system32\conhost.exe 0x4' -or $child.CreationDate -lt $process.CreationDate -or
        (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($child.ProcessId)")){
        throw 'A non-console child exists; inspect instead of terminating'
    }
    $consoleHosts+=@{process_id=$child.ProcessId;creation_utc=$child.CreationDate.ToUniversalTime().ToString('o');
        executable=$child.ExecutablePath;command_line=$child.CommandLine;explicitly_terminated=$false}
}
$evidence=@{kind='axone_arbor_foundations_wait_cancellation';schema_version=1;reason='superseded_before_build_by_registered_91_case_transaction_scope';
    cancelled_utc=[DateTime]::UtcNow.ToString('o');process_id=$launch.process_id;process_creation_utc=$launch.process_creation_utc;
    root_commit=$launch.root_commit;exact_creation_and_wrapper_verified=$true;builds_started=$false;models_executed=$false;
    native_cases_executed=0;original_state_preserved=$true;console_hosts=$consoleHosts;source_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    launch_sha256=(Get-FileHash -LiteralPath "$control\launch.json").Hash.ToLowerInvariant();
    state_sha256=(Get-FileHash -LiteralPath "$control\state.json").Hash.ToLowerInvariant()}
Stop-Process -Id $launch.process_id -Force
if(Get-CimInstance Win32_Process -Filter "ProcessId=$($launch.process_id)"){throw 'Waiter still exists; do not launch a replacement'}
$evidence|ConvertTo-Json -Depth 7|Set-Content -LiteralPath $receipt -Encoding UTF8
$evidence|ConvertTo-Json -Compress
