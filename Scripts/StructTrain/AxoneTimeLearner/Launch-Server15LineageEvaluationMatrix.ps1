[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExecutionRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControlRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$ControlLaunchSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$BindingResultSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$InitializerSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\lineage-evaluation-v4-matrix-control-01"
$producer=Join-Path $PSScriptRoot 'Run-Server15LineageEvaluationMatrix.ps1'
$seal="$control\Seal-Server15Attempt-lineage-evaluation-v4-01.py"
if(Test-Path -LiteralPath $output){throw 'Fresh control owner namespace required'}
foreach($item in @(@{path=$producer;sha=$ControllerSha256},@{path=$seal;sha=$SealSha256})){
    if((Get-FileHash -LiteralPath $item.path).Hash -ne $item.sha){throw 'Staged producer differs from declared bytes'}
}
$bindingPath="$control\lineage-evaluation-v4-binding-01\result.json"
if((Get-FileHash -LiteralPath $bindingPath).Hash.ToLowerInvariant() -ne $BindingResultSha256){throw 'Binding result changed'}
$binding=Get-Content -LiteralPath $bindingPath -Raw|ConvertFrom-Json
if($binding.analysis_complete -ne $true -or $binding.models_executed -ne $false -or $binding.root_commit -ne $ControlRootCommit){throw 'Complete matching runtime binding required'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Control producer syntax is invalid'}
$null=New-Item -ItemType Directory -Path $output
$header="`$output='$output'`n`$rootCommit='$ExecutionRootCommit'`n`$producer='$producer'`n`$controlRoot='$ControlRootCommit'`n`$controlLaunchSha='$ControlLaunchSha256'`n`$bindingResultSha='$BindingResultSha256'`n`$sealSha='$SealSha256'`n`$initializerSha='$InitializerSha256'`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
try {
    & $producer -ExecutionRootCommit $rootCommit -ControlRootCommit $controlRoot -ControlLaunchSha256 $controlLaunchSha -BindingResultSha256 $bindingResultSha -SealSha256 $sealSha -InitializerSha256 $initializerSha *> "$output\controller.log"
    if($LASTEXITCODE){throw 'Control producer returned a failure'}
} catch {
    $_|Out-String|Add-Content -LiteralPath "$output\controller.log"
    if(!(Test-Path -LiteralPath "$output\state.json")){
        @{kind='axone_lineage_evaluation_recovery_matrix';schema_version=1;root_commit=$rootCommit;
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
@{kind='axone_lineage_evaluation_matrix_launch';schema_version=1;root_commit=$ExecutionRootCommit;
  process_id=$created.ProcessId;process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
  controller_sha256=$ControllerSha256;seal_sha256=$SealSha256;
  control_root_commit=$ControlRootCommit;control_launch_sha256=$ControlLaunchSha256;binding_result_sha256=$BindingResultSha256;
  initializer_sha256=$InitializerSha256;
  launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$ExecutionRootCommit;output=$output}|ConvertTo-Json -Compress
