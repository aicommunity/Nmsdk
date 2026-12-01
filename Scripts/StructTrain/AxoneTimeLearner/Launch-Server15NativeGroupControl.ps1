[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [switch]$TenWorkers
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\native-group-control-01"
$producer="$control\Validate-Server15NativeGroupControl-v1.ps1"
if($TenWorkers){$output="$control\native-group-ten-control-01";$producer="$control\Validate-Server15NativeGroupControl-ten-v1.ps1"}
if(Test-Path -LiteralPath $output){throw 'Fresh native group pipeline namespace required'}
if((Get-FileHash -LiteralPath $producer).Hash -ne $ControllerSha256){throw 'Native group controller changed'}
$adapter="$control\Seal-Server15Attempt-native-group-control-v1.py"
if($TenWorkers){$adapter="$control\Seal-Server15Attempt-ten-worker-control-v1.py"}
if((Get-FileHash -LiteralPath $adapter).Hash -ne $SealSha256){throw 'Native group archive adapter changed'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Native group controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$header="`$output='$output'`n`$rootCommit='$RootCommit'`n`$producer='$producer'`n`$sealSha='$SealSha256'`n"
$header+="`$tenWorkers=`$$($TenWorkers.IsPresent.ToString().ToLowerInvariant())`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$state=@{kind='axone_native_group_control_sequence';schema_version=1;root_commit=$rootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;
    native_controls_complete=$false;independent_physical_parity_accepted=$false;scientific_matrix_complete=$false}
$state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8
try {
    & $producer -RootCommit $rootCommit -SealSha256 $sealSha -TenWorkers:$tenWorkers *> "$output\controller.log"
    $state.complete=$true;$state.native_controls_complete=$true;$state.independent_physical_parity_accepted=$true
} catch {$state.error=$_.Exception.Message;$_|Out-String|Add-Content -LiteralPath "$output\controller.log"}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8}
'@
$wrapper=$header+$body
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseInput($wrapper,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Native group wrapper syntax is invalid'}
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $code";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw "Native group worker creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_native_group_control_launch';schema_version=1;root_commit=$RootCommit;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    producer_sha256=$ControllerSha256;seal_sha256=$SealSha256;launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
