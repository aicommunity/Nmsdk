[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][string]$PreparationPath,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$InitializerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$OperationsCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$CapsuleSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$CapsulePolicySha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ConfigurationSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\lineage-evaluation-memory-v5-control-01"
$producer=Join-Path $PSScriptRoot 'Validate-Server15P6V5Controls.ps1'
$seal=Join-Path $PSScriptRoot 'Seal-Server15Attempt.py'
if(Test-Path -LiteralPath $output){throw 'Fresh control owner namespace required'}
foreach($item in @(@{path=$producer;sha=$ControllerSha256},@{path=$seal;sha=$SealSha256})){
    if((Get-FileHash -LiteralPath $item.path).Hash -ne $item.sha){throw 'Staged producer differs from declared bytes'}
}
foreach($item in @(@{name='runtime_execution_capsule.py';sha=$CapsuleSha256},@{name='runtime-capsule-v1.json';sha=$CapsulePolicySha256},
                  @{name='Initialize-Server15-reference-v4.ps1';sha=$InitializerSha256},@{name='P6-memory-v5-controls-v1.json';sha=$ConfigurationSha256})){
    if((Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $item.name)).Hash.ToLowerInvariant() -ne $item.sha){throw 'Control bundle differs'}
}
$preparation=Get-Content -LiteralPath $PreparationPath -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.models_executed -ne $false){throw 'Complete source preparation required'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Control producer syntax is invalid'}
$null=New-Item -ItemType Directory -Path $output
$header="`$output='$output'`n`$rootCommit='$RootCommit'`n`$producer='$producer'`n`$preparationPath='$PreparationPath'`n`$sealSha='$SealSha256'`n`$initializerSha='$InitializerSha256'`n`$operationsCommit='$OperationsCommit'`n`$capsuleSha='$CapsuleSha256'`n`$capsulePolicySha='$CapsulePolicySha256'`n`$configurationSha='$ConfigurationSha256'`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
try {
    & $producer -RootCommit $rootCommit -PreparationPath $preparationPath -SealSha256 $sealSha -InitializerSha256 $initializerSha `
        -OperationsCommit $operationsCommit -CapsuleSha256 $capsuleSha -CapsulePolicySha256 $capsulePolicySha `
        -ConfigurationSha256 $configurationSha *> "$output\controller.log"
    if($LASTEXITCODE){throw 'Control producer returned a failure'}
} catch {
    $_|Out-String|Add-Content -LiteralPath "$output\controller.log"
    if(!(Test-Path -LiteralPath "$output\state.json")){
        @{kind='axone_lineage_evaluation_recovery_controls';schema_version=1;root_commit=$rootCommit;
          process_id=$PID;finished=$true;complete=$false;error=$_.Exception.Message}|
            ConvertTo-Json|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8
    }
    exit 1
}
'@
$wrapper=$header+$body;$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseInput($wrapper,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Control wrapper syntax is invalid'}
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $code";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw "Control owner creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_lineage_evaluation_control_launch';schema_version=2;root_commit=$RootCommit;operations_commit=$OperationsCommit;
  process_id=$created.ProcessId;process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
  controller_sha256=$ControllerSha256;seal_sha256=$SealSha256;
  initializer_sha256=$InitializerSha256;
  capsule_sha256=$CapsuleSha256;capsule_policy_sha256=$CapsulePolicySha256;configuration_sha256=$ConfigurationSha256;
  preparation_path=$PreparationPath;preparation_sha256=(Get-FileHash -LiteralPath $PreparationPath).Hash.ToLowerInvariant();
  launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
