[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ControllerSourceCommit)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$output="$control\native-group-ten-control-02"
$producer=Join-Path $PSScriptRoot 'Resume-Server15TenWorkerControl.ps1'
$source=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$preparation=Get-Content -LiteralPath (Join-Path (Split-Path $source) 'result.json') -Raw|ConvertFrom-Json
if($preparation.analysis_complete -ne $true -or $preparation.root_commit -ne $ControllerSourceCommit -or $preparation.unit_tests -ne 17){throw 'Qualified recovery source required'}
foreach($record in $preparation.source_records){
    $path=Join-Path $source $record.workspace_path
    if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Recovery producer changed after qualification'}
}
if(Test-Path -LiteralPath $output){throw 'Fresh recovery control namespace required'}
New-Item -ItemType Directory -Path $output|Out-Null
$wrapper=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
& '__PRODUCER__' -ControllerSourceCommit '__CONTROLLER__' *> '__OUTPUT__\controller.log'
'@
$wrapper=$wrapper.Replace('__PRODUCER__',$producer).Replace('__CONTROLLER__',$ControllerSourceCommit).Replace('__OUTPUT__',$output)
$path="$output\worker-wrapper.ps1";[IO.File]::WriteAllText($path,$wrapper,(New-Object Text.UTF8Encoding($false)))
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Recovery wrapper syntax invalid'}
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$path`"";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw 'Recovery worker creation failed'}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_native_group_control_launch';schema_version=2;root_commit='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1';
    controller_source_commit=$ControllerSourceCommit;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');wrapper=$wrapper;
    producer_sha256=(Get-FileHash -LiteralPath $producer).Hash.ToLowerInvariant();
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 10|Set-Content -LiteralPath "$output\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;output=$output;controller_source_commit=$ControllerSourceCommit}|ConvertTo-Json -Compress
