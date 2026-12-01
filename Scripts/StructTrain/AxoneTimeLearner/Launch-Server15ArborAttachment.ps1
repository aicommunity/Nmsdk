[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\arbor-attachment-engineering-04"
$producer="$control\Validate-Server15ArborAttachment-v4.ps1"
if(Test-Path -LiteralPath $output){throw 'Fresh arbor-attachment admission namespace required'}
if((Get-FileHash -LiteralPath $producer).Hash -ne $ControllerSha256){throw 'Arbor attachment controller changed'}
if((Get-FileHash -LiteralPath "$control\Seal-Server15Attempt-arbor-attachment-v1.py").Hash -ne $SealSha256){throw 'Arbor attachment archive adapter changed'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Arbor attachment controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$wrapper=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$output='__OUTPUT__'
$state=@{kind='axone_arbor_attachment_engineering_sequence';schema_version=1;root_commit='__ROOT__';
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;native_execution_only=$false;independent_analysis_complete=$false;full_P8_completed=$false;m4_independent_analysis_complete=$null}
$state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8
try {
    & '__PRODUCER__' -RootCommit '__ROOT__' -SealSha256 '__SEAL__' *> "$output\controller.log"
    $state.complete=$true
    $state.m4_independent_analysis_complete=$true
} catch {$state.error=$_.Exception.Message;$_|Out-String|Add-Content -LiteralPath "$output\controller.log"}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8}
'@
$wrapper=$wrapper.Replace('__OUTPUT__',$output).Replace('__ROOT__',$RootCommit).Replace('__PRODUCER__',$producer).Replace('__SEAL__',$SealSha256)
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $code";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw "Arbor attachment worker creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_arbor_attachment_engineering_launch';schema_version=1;root_commit=$RootCommit;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    producer_sha256=$ControllerSha256;seal_sha256=$SealSha256;launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
