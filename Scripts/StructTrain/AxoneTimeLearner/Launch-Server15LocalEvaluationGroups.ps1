[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PublicationHelperSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\local-evaluation-group-matrix-control-01"
$producer="$control\Validate-Server15LocalEvaluationGroups-v1.ps1"
if(Test-Path -LiteralPath $output){throw 'Fresh main matrix controller namespace required'}
foreach($item in @(@{path=$producer;sha=$ControllerSha256},
    @{path="$control\Seal-Server15Attempt-local-p6-group-control-v1.py";sha=$SealSha256},
    @{path="$control\local_evaluation_group_publication-v1.py";sha=$PublicationHelperSha256})) {
    if((Get-FileHash -LiteralPath $item.path).Hash -ne $item.sha){throw 'Main matrix staged producer changed'}
}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Main matrix controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$header="`$output='$output'`n`$rootCommit='$RootCommit'`n`$producer='$producer'`n`$sealSha='$SealSha256'`n`$helperSha='$PublicationHelperSha256'`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$state=@{kind='axone_local_evaluation_group_controller_sequence';schema_version=1;root_commit=$rootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;
    evaluation_matrix_complete=$false;classification_evaluated=$false;scientific_matrix_complete=$false;native_parallelism=10;reader_parallelism=1}
function Save-State {
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.tmp" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp" -Destination "$output\state.json" -Force
}
Save-State
try {
    & $producer -RootCommit $rootCommit -SealSha256 $sealSha -PublicationHelperSha256 $helperSha *> "$output\controller.log"
    $state.complete=$true;$state.evaluation_matrix_complete=$true;$state.classification_evaluated=$true
} catch {$state.error=$_.Exception.Message;$_|Out-String|Add-Content -LiteralPath "$output\controller.log"}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
'@
$wrapper=$header+$body;$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseInput($wrapper,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Main matrix wrapper syntax is invalid'}
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $code";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw "Main matrix worker creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_local_evaluation_group_controller_launch';schema_version=1;root_commit=$RootCommit;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    controller_sha256=$ControllerSha256;seal_sha256=$SealSha256;publication_helper_sha256=$PublicationHelperSha256;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
