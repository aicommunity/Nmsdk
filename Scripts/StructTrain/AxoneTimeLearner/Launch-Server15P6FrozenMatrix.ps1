[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ProducerCommit)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$control='C:\Projects\nmsdk-axone-control'
$entry=Join-Path $PSScriptRoot 'Own-Server15P6FrozenMatrix.py'
$launch=Join-Path $control 'p6-frozen-matrix-recovery-host-01.launch.json'
$log='E:\Nmsdk-AxoneTimeLearner-Data\Launches\p6-frozen-matrix-recovery-host-01.log'
foreach($path in @($launch,$log,
    'C:\Projects\nmsdk-axone-control\lineage-evaluation-v5-matrix-control-02',
    'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\local-p6-group-matrix-41f4f1c4-execution-02',
    'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p6-frozen-matrix-recovery-owner-01')){
    if(Test-Path -LiteralPath $path){throw "Fresh recovery namespace required: $path"}
}
& $python -I -S -B $entry --producer-commit $ProducerCommit --check-only
if($LASTEXITCODE){throw 'Real preflight and published ownership package required'}
$wrapper="& '$python' -I -S -B '$entry' --producer-commit '$ProducerCommit' *> '$log'"
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseInput($wrapper,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Recovery host wrapper syntax is invalid'}
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $encoded";
    CurrentDirectory=$PSScriptRoot}
if($created.ReturnValue -ne 0){throw "Recovery host creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_P6_frozen_matrix_host_launch';schema_version=1;producer_commit=$ProducerCommit;
  frozen_root_commit='41f4f1c4632c520791c84e19d747b8e751b0d879';process_id=$created.ProcessId;
  process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
  launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
  original_native_replayed=$false;matrix_owner_has_separate_bounded_job=$true}|
    ConvertTo-Json -Depth 6|Set-Content -LiteralPath $launch -Encoding UTF8
@{host_started=$true;host_pid=$created.ProcessId;launch=$launch}|ConvertTo-Json -Compress
