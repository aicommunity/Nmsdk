[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ProducerCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$QualificationSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control'
$output="$control\p6-calibration-replay-wait-01"
$qualification=Join-Path $PSScriptRoot 'qualification.json'
if((Get-FileHash -LiteralPath $qualification).Hash.ToLowerInvariant() -ne $QualificationSha256){throw 'Replay qualification changed'}
$q=Get-Content -LiteralPath $qualification -Raw|ConvertFrom-Json
if($q.analysis_complete -ne $true -or $q.source_commit -ne $ProducerCommit -or
   $q.new_waiter_tests -ne 4 -or $q.reused_reader_tests -ne 5 -or $q.models_executed -ne $false){throw 'Qualified replay sources required'}
foreach($record in $q.source_records){
    $path=Join-Path $PSScriptRoot $record.name
    if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or
       (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Replay source changed'}
}
if((Get-FileHash -LiteralPath "$control\lineage-evaluation-v4-matrix-control-01\launch.json").Hash -ne
    '7BD8843E1F3A64EFB079B6911ACA044CA01A9A7A7CA3844D653E69F91A374800'){throw 'P6 parent changed'}
if(Test-Path -LiteralPath $output){throw 'Fresh replay owner required'}
$null=New-Item -ItemType Directory -Path $output
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$worker=Join-Path $PSScriptRoot 'Run-Server15P6CalibrationReplayWhenSealed.py'
$command="`"$python`" -I -S -B `"$worker`" --producer-commit $ProducerCommit"
$startup=New-CimInstance -CimClass (Get-CimClass Win32_ProcessStartup) -ClientOnly -Property @{ShowWindow=[uint16]0}
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine=$command;CurrentDirectory=$output;ProcessStartupInformation=$startup}
if($created.ReturnValue -ne 0){throw "Replay owner creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_p6_calibration_replay_wait_launch';schema_version=1;producer_commit=$ProducerCommit;
  process_id=$created.ProcessId;process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');
  command=$command;qualification_sha256=$QualificationSha256;
  launcher_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();models_executed=$false}|
    ConvertTo-Json -Depth 6|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;output=$output}|ConvertTo-Json -Compress
