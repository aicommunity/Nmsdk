[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PublicationHelperSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if($RootCommit -ne '17867dbdc49305041e8538c5a71d23c0839ae37b'){throw 'Preserve qualified P6 branch 81 scientific source'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\local-evaluation-group-matrix-control-06"
$producer=Join-Path $PSScriptRoot 'Resume-Server15LocalEvaluationGroups.ps1'
$source=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $source) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.p6_scientific_root -ne $RootCommit -or
   $preparation.local_memory_admission_checked -ne $true -or
   $preparation.rebinding_publication_checked -ne $true -or
   $preparation.local_p6_recovery_scripts_checked -ne $true -or
   $preparation.existing_shared_decoder_admission_checked -ne $true){throw 'Qualified P6 recovery source and real decoder admission required'}
foreach($record in $preparation.source_records){
    $path=Join-Path $source $record.workspace_path
    if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Qualified P6 recovery source changed'}
}
$prior="$control\local-evaluation-group-matrix-control-05"
if(Test-Path -LiteralPath "$prior\publication.json"){throw 'Superseded P6 queue must remain unpublished'}
$old=Get-Content -LiteralPath "$prior\state.json" -Raw|ConvertFrom-Json
$oldOwner=Get-Content -LiteralPath "$prior\launch.json" -Raw|ConvertFrom-Json
if($old.complete -ne $false -or $old.evaluation_matrix_complete -ne $false -or
   $old.root_commit -ne 'a16b2b379b7cb94056fd13ede31e706222ae2290' -or $old.process_id -ne 3744 -or
   $oldOwner.root_commit -ne $old.root_commit -or $oldOwner.process_id -ne 3744 -or
   $oldOwner.controller_source_commit -ne '48f074ada9cbbfce1aefb8c4056e9d8ef59867e9' -or
   $oldOwner.process_creation_utc -ne '2026-12-01T19:01:11.4017640Z'){throw 'Superseded P6 owner changed'}
$oldProcess=Get-CimInstance Win32_Process -Filter 'ProcessId=3744'
if($oldProcess){
    if($oldProcess.CreationDate.ToUniversalTime().ToString('o') -ne $oldOwner.process_creation_utc -or $old.finished -eq $true){throw 'Superseded P6 PID reused'}
    $phase=Get-Content -LiteralPath "$prior\progress.json" -Raw|ConvertFrom-Json
    if($phase.phase -ne 'waiting_for_publication'){throw 'Prior P6 has not released its preparation lock'}
} elseif($old.finished -ne $true){throw 'Superseded P6 disappeared without terminal state'}
if(Test-Path -LiteralPath $output){throw 'Fresh main matrix controller namespace required'}
foreach($item in @(@{path=$producer;sha=$ControllerSha256},
    @{path="$control\Seal-Server15Attempt-local-p6-group-control-v1.py";sha=$SealSha256},
    @{path="$control\local_evaluation_group_publication-v2.py";sha=$PublicationHelperSha256})) {
    if((Get-FileHash -LiteralPath $item.path).Hash -ne $item.sha){throw 'Main matrix staged producer changed'}
}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Main matrix controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$header="`$output='$output'`n`$rootCommit='$RootCommit'`n`$producer='$producer'`n`$sealSha='$SealSha256'`n`$helperSha='$PublicationHelperSha256'`n"
$header+="`$controllerCommit='$ControllerSourceCommit'`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$state=@{kind='axone_local_evaluation_group_controller_sequence';schema_version=1;root_commit=$rootCommit;
    controller_source_commit=$controllerCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;
    evaluation_matrix_complete=$false;classification_evaluated=$false;scientific_matrix_complete=$false;native_parallelism=10;reader_parallelism=1}
function Save-State {
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.tmp" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp" -Destination "$output\state.json" -Force
}
Save-State
try {
    & $producer -RootCommit $rootCommit -SealSha256 $sealSha -PublicationHelperSha256 $helperSha -ControllerSourceCommit $controllerCommit *> "$output\controller.log"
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
    controller_source_commit=$ControllerSourceCommit;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    controller_sha256=$ControllerSha256;seal_sha256=$SealSha256;publication_helper_sha256=$PublicationHelperSha256;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
