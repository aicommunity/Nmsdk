[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PublicationHelperSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$P6ExecutionRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$P6LaunchSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if($RootCommit -ne '5c1638dd29560b806a1d551e2d5d38e741169d99'){throw 'Qualified memory-fixed P4 scientific source required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\main-group-matrix-control-08"
$p6LaunchPath="$control\lineage-evaluation-v5-matrix-control-02\launch.json"
if((Get-FileHash -LiteralPath $p6LaunchPath).Hash -ne $P6LaunchSha256){throw 'Published P6 v5 launch changed'}
$p6Launch=Get-Content -LiteralPath $p6LaunchPath -Raw|ConvertFrom-Json
if($p6Launch.kind -ne 'axone_P6_frozen_matrix_recovery_launch' -or
   $p6Launch.root_commit -ne $P6ExecutionRootCommit -or
   $p6Launch.controller_source_commit -ne '510ccec28cb7fbec7bc2ae39b91b5077d85a4923' -or
   $p6Launch.control_root_commit -ne '5a7068e2e8954cc627474e32cb85e2cb02e809a8'){
    throw 'Published source-bound P6 v5 launch required'
}
$producer=Join-Path $PSScriptRoot 'Resume-Server15MainGroupMatrix.ps1'
$source=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $source) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or
   $preparation.p4_scientific_root -ne $RootCommit -or $preparation.main_p4_recovery_scripts_checked -ne $true -or
   $preparation.memory_admission_checked -ne $true -or $preparation.fixed_coordinator_qualified -ne $true){throw 'Qualified auxiliary P4 recovery source required'}
foreach($record in $preparation.source_records){
    $path=Join-Path $source $record.workspace_path
    if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Qualified P4 recovery source changed'}
}
$prior07="$control\main-group-matrix-control-07"
$owner07=Get-Content -LiteralPath "$prior07\launch.json" -Raw|ConvertFrom-Json
$state07=Get-Content -LiteralPath "$prior07\state.json" -Raw|ConvertFrom-Json
if($owner07.root_commit -ne $RootCommit -or $owner07.process_id -ne 9884 -or
   $owner07.process_creation_utc -ne '2026-12-02T12:56:57.8876430Z' -or
   $state07.process_id -ne $owner07.process_id -or $state07.root_commit -ne $RootCommit -or
   $state07.finished -ne $true -or $state07.complete -ne $false -or
   $state07.training_matrix_complete -ne $false -or
   $state07.error -ne 'P6 predecessor not complete; no P4 work started' -or
   (Test-Path -LiteralPath "$prior07\publication.json")){
    throw 'Retain the closed unused P4-07 predecessor'
}
$process07=Get-CimInstance Win32_Process -Filter 'ProcessId=9884'
if($process07 -and $process07.CreationDate.ToUniversalTime().ToString('o') -eq $owner07.process_creation_utc){
    throw 'P4-07 is still live'
}
$old=Get-Content -LiteralPath "$control\main-group-matrix-control-02\state.json" -Raw|ConvertFrom-Json
if($old.finished -ne $true -or $old.complete -ne $false -or $old.training_matrix_complete -ne $false -or
   $old.root_commit -ne 'dc62491351152e4562af6eca54f111a27b114461' -or $old.process_id -ne 6236){throw 'Prior grouped P4 controller not terminal'}
$oldProcess=Get-CimInstance Win32_Process -Filter 'ProcessId=6236'
if($oldProcess -and $oldProcess.CreationDate.ToUniversalTime().ToString('o') -eq '2026-12-01T18:46:42.1022780Z'){throw 'Prior grouped P4 controller still live'}
foreach($number in @('03','04','05')){
    $prior="$control\main-group-matrix-control-$number"
    $owner=Get-Content -LiteralPath "$prior\launch.json" -Raw|ConvertFrom-Json
    $terminal=Get-Content -LiteralPath "$prior\state.json" -Raw|ConvertFrom-Json
    if($owner.root_commit -ne '696fc1a72bd6e5be97ed305c82c7c4689e32df1d' -or $terminal.root_commit -ne $owner.root_commit -or
       $owner.process_id -ne $terminal.process_id -or $terminal.finished -ne $true -or
       $terminal.complete -ne $false -or $terminal.training_matrix_complete -ne $false -or
       $terminal.error -ne 'P6 predecessor not complete; no P4 work started'){
        throw 'Retain the closed negative P4 predecessors'
    }
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.process_id)"
    if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -eq $owner.process_creation_utc){throw 'Prior P4 predecessor still live'}
}
if(Test-Path -LiteralPath $output){throw 'Fresh main matrix controller namespace required'}
$cancelled="$control\main-group-matrix-control-06"
$cancel=Get-Content -LiteralPath "$cancelled\cancellation-01.json" -Raw|ConvertFrom-Json
if($cancel.kind -ne 'axone_idle_P4_wait_cancellation' -or $cancel.process_id -ne 10580 -or
   $cancel.process_creation_utc -ne '2026-12-02T11:54:56.9284240Z' -or
   $cancel.retained_kernel_handles_used -ne $true -or $cancel.all_owned_processes_closed -ne $true -or
   $cancel.builds_started -ne $false -or $cancel.models_executed -ne $false){throw 'Retain exact idle P4-06 cancellation'}
foreach($record in $cancel.original_state_and_launch_preserved.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path $cancelled $record.Name)).Hash.ToLowerInvariant() -ne $record.Value){
        throw 'Original P4-06 state changed after cancellation'
    }
}
$oldProcess=Get-CimInstance Win32_Process -Filter 'ProcessId=10580'
if($oldProcess -and $oldProcess.CreationDate.ToUniversalTime().ToString('o') -eq $cancel.process_creation_utc){throw 'Cancelled waiter still live'}
foreach($item in @(@{path=$producer;sha=$ControllerSha256},
    @{path="$control\Seal-Server15Attempt-main-memory-recovery-v3.py";sha=$SealSha256},
    @{path="$control\main_group_matrix_publication-main-memory-recovery-v3.py";sha=$PublicationHelperSha256})) {
    if((Get-FileHash -LiteralPath $item.path).Hash -ne $item.sha){throw 'Main matrix staged producer changed'}
}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Main matrix controller syntax is invalid'}
New-Item -ItemType Directory -Path $output|Out-Null
$header="`$output='$output'`n`$rootCommit='$RootCommit'`n`$producer='$producer'`n`$sealSha='$SealSha256'`n`$helperSha='$PublicationHelperSha256'`n"
$header+="`$controllerCommit='$ControllerSourceCommit'`n"
$header+="`$p6Root='$P6ExecutionRootCommit'`n`$p6LaunchSha='$P6LaunchSha256'`n"
$body=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$state=@{kind='axone_main_group_matrix_controller_sequence';schema_version=1;root_commit=$rootCommit;
    controller_source_commit=$controllerCommit;
    p6_execution_root_commit=$p6Root;p6_launch_sha256=$p6LaunchSha;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;
    training_matrix_complete=$false;classification_evaluated=$false;scientific_matrix_complete=$false;native_parallelism=10;reader_parallelism=1}
function Save-State {
    $state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.tmp" -Encoding UTF8
    Move-Item -LiteralPath "$output\state.tmp" -Destination "$output\state.json" -Force
}
Save-State
try {
    & $producer -RootCommit $rootCommit -SealSha256 $sealSha -PublicationHelperSha256 $helperSha -ControllerSourceCommit $controllerCommit `
        -P6ExecutionRootCommit $p6Root -P6LaunchSha256 $p6LaunchSha *> "$output\controller.log"
    $state.complete=$true;$state.training_matrix_complete=$true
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
@{kind='axone_main_group_matrix_controller_launch';schema_version=1;root_commit=$RootCommit;process_id=$created.ProcessId;
    controller_source_commit=$ControllerSourceCommit;
    p6_execution_root_commit=$P6ExecutionRootCommit;p6_launch_sha256=$P6LaunchSha256;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    controller_sha256=$ControllerSha256;seal_sha256=$SealSha256;publication_helper_sha256=$PublicationHelperSha256;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;root_commit=$RootCommit;output=$output}|ConvertTo-Json -Compress
