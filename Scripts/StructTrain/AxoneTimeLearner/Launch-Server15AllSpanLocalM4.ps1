[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control'
$producer="$control\Validate-Server15AllSpanLocalM4-after-observer-v1.ps1"
$output="$control\all-span-local-sequence-02"
if(Test-Path -LiteralPath $output){throw 'Fresh all-span controller namespace required'}
if((Get-FileHash -LiteralPath $producer).Hash -ne $ControllerSha256){throw 'All-span controller changed'}
if((Get-FileHash -LiteralPath "$control\Seal-Server15Attempt-after-observer-v1.py").Hash -ne $SealSha256){throw 'Archive adapter changed'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'All-span controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$wrapper=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$output='__OUTPUT__'
$state=@{kind='axone_all_spans_local_m4_sequence';schema_version=1;root_commit='__ROOT__';
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false}
$state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8
try {
    & '__PRODUCER__' -RootCommit '__ROOT__' -SealSha256 '__SEAL__' `
        -SourceBranch 'work/axone_timelearner/40-five-duration-after-observer' *> "$output\controller.log"
    $state.complete=$true
} catch {$state.error=$_.Exception.Message;$_|Out-String|Add-Content -LiteralPath "$output\controller.log"}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8}
'@
$wrapper=$wrapper.Replace('__OUTPUT__',$output).Replace('__ROOT__',$RootCommit).Replace('__PRODUCER__',$producer).Replace('__SEAL__',$SealSha256)
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$start=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $encoded";
    CurrentDirectory=$control}
if($start.ReturnValue -ne 0){throw "All-span controller creation failed: $($start.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($start.ProcessId)"
@{kind='axone_all_spans_local_m4_sequence_launch';schema_version=1;root_commit=$RootCommit;
    process_id=$start.ProcessId;process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');
    producer_sha256=$ControllerSha256;seal_sha256=$SealSha256;wrapper=$wrapper;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$start.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
