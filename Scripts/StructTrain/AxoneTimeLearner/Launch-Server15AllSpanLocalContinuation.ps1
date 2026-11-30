[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$EngineeringRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PlanSha256
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\all-span-local-continuation-01"
$producer="$control\Resume-Server15AllSpanLocalM4-v1.ps1"
$plan='C:\Projects\nmsdk-axone-timelearner\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\P5\all-spans-continuation-v1\plan.json'
$engineering="$control\arbor-attachment-engineering-03"
if(Test-Path -LiteralPath $output){throw 'Fresh continuation namespace required'}
if((Get-FileHash -LiteralPath $producer).Hash -ne $ControllerSha256 -or
    (Get-FileHash -LiteralPath $plan).Hash -ne $PlanSha256){throw 'Continuation producer or plan changed'}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($producer,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Invalid continuation controller syntax'}
$launch=Get-Content -LiteralPath "$engineering\launch.json" -Raw|ConvertFrom-Json
if($launch.root_commit -ne $EngineeringRootCommit){throw 'Unexpected engineering owner'}
New-Item -ItemType Directory -Path $output|Out-Null
Copy-Item -LiteralPath $plan -Destination "$output\plan.json"
$wrapper=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$output='__OUTPUT__';$engineering='__ENGINEERING__'
$state=@{kind='axone_all_spans_local_continuation_sequence';schema_version=1;process_id=$PID;
    started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;phase='waiting_for_engineering_process_closure';
    remaining_spans_ms=@(50,100,200,480);completed_25_ms_reexecuted=$false;new_dendritic_training=$false;
    engineering_process_id=__OWNER__;engineering_process_creation_utc='__CREATED__';engineering_root_commit='__ROOT__'}
function Save-State{$state|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$output\state.json" -Encoding UTF8}
Save-State
try {
    while($true){
        $prior=Get-Content -LiteralPath "$engineering\state.json" -Raw|ConvertFrom-Json
        if($prior.root_commit -ne $state.engineering_root_commit -or $prior.process_id -ne $state.engineering_process_id){throw 'Engineering owner state replaced'}
        $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($state.engineering_process_id)"
        if($process -and $process.CreationDate.ToUniversalTime().ToString('o') -ne $state.engineering_process_creation_utc){throw 'Engineering process identity reused'}
        if($prior.finished -eq $true -and !$process){$state.engineering_native_sequence_complete=$prior.complete;break}
        if(!$process -and $prior.finished -ne $true){throw 'Engineering process disappeared without terminal state'}
        Start-Sleep -Seconds 15
    }
    # P5 uses the accepted 0a8795fa runtime. P8 success is not a scientific
    # prerequisite; only process closure and the controller's locks are required.
    $state.phase='continuation_controller';Save-State
    if((Get-FileHash -LiteralPath '__PRODUCER__').Hash -ne '__CONTROLLERSHA__' -or
        (Get-FileHash -LiteralPath "$output\plan.json").Hash -ne '__PLANSHA__'){throw 'Staged continuation inputs changed'}
    & '__PRODUCER__' -PlanPath "$output\plan.json" -PlanSha256 '__PLANSHA__' *> "$output\controller.log"
    $state.complete=$true;$state.phase='complete'
} catch {$state.error=$_.Exception.Message;$state.phase='failed';$_|Out-String|Add-Content -LiteralPath "$output\controller.log"}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
'@
$wrapper=$wrapper.Replace('__OUTPUT__',$output).Replace('__ENGINEERING__',$engineering).Replace('__OWNER__',[string]$launch.process_id).
    Replace('__CREATED__',$launch.process_creation_utc).Replace('__ROOT__',$EngineeringRootCommit).Replace('__PRODUCER__',$producer).
    Replace('__CONTROLLERSHA__',$ControllerSha256).Replace('__PLANSHA__',$PlanSha256)
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $code";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw "Continuation worker creation failed: $($created.ReturnValue)"}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_all_spans_local_continuation_launch';schema_version=1;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    producer_sha256=$ControllerSha256;plan_sha256=$PlanSha256;engineering_launch=$launch;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 9|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;output=$output}|ConvertTo-Json -Compress
