[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Only the declared archive authority is admitted'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$proof=Join-Path $ctl 'bound-runtime-control-219-n15-first-execution-proof-01.json'
if(Test-Path -LiteralPath $proof){throw 'First-execution admission already consumed'}
$old=Join-Path $ctl 'bound-runtime-control-219-01'
$contract='E:\Nmsdk-AxoneTimeLearner-Exchange\Control\bound-runtime-control-219-01\n15.json'
if((Get-FileHash -LiteralPath $contract).Hash -ne '4DD5D29102F038F19DD77D7DE85EC8AA5C6199184CCB411DD11DF20275D1B0F8'){throw 'The original assignment changed'}
$value=[IO.File]::ReadAllText($contract)|ConvertFrom-Json
$claim=Join-Path $data $value.primary_claim.archive_relative
$receipt=[IO.Path]::ChangeExtension($claim,'.started.json')
$native=Join-Path $data 'NativeChecks\bound-control-0af2f8e0-n15-01'
$runtime=Join-Path $data 'Runtime\bound-control-0af2f8e0-n15-01'
foreach($path in @($receipt,$native,$runtime)){if(Test-Path -LiteralPath $path){throw 'First execution is not proven: prior Native or start receipt exists'}}
$processes=@(Get-CimInstance Win32_Process|Where-Object {$_.ExecutablePath -like '*bound-control-0af2f8e0-n15*'})
if($processes.Count){throw 'A previous control model remains alive'}
$service=New-Object -ComObject 'Schedule.Service';$service.Connect()
$prior=$service.GetFolder('\').GetTask('AX219-Bound-Runtime-Physical-Control-01')
if($prior.State -ne 3 -or $prior.LastTaskResult -ne 1){throw 'Original owner is not a terminal failed task'}
$errorText=[IO.File]::ReadAllText((Join-Path $old 'stderr.log'))
if(!$errorText.StartsWith('fatal: detected dubious ownership') -or !$errorText.Contains('source_closure')){throw 'The original finite preflight failure differs'}
$processResult=[IO.File]::ReadAllText((Join-Path $old 'process-result.json'))|ConvertFrom-Json
if($processResult.returncode -ne 1){throw 'Original process exit differs'}
$records=foreach($name in @('stderr.log','stdout.log','process-result.json')){$path=Join-Path $old $name;@{path=$path;bytes=(Get-Item -LiteralPath $path).Length;sha256=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant()}}
$record=[ordered]@{kind='axone_bound_control_first_execution_after_source_preflight';complete=$true;execution_node='AQUA3060';attempt_id=$value.attempt_id;
 compiled_root_commit=$value.compiled_root_commit;original_failed_owner_preserved=$true;original_task_result=$prior.LastTaskResult;
 native_output_absent=$true;private_runtime_absent=$true;start_receipt_absent=$true;live_control_models=0;native_repeated=$false;
 original_primary_claim_preserved=$true;original_contract_sha256=(Get-FileHash -LiteralPath $contract).Hash.ToLowerInvariant();evidence=$records;
 correction='Use the existing elevated interactive execution context; no Git ownership or safe.directory changes';observed_utc=[DateTime]::UtcNow.ToString('o')}
[IO.File]::WriteAllText($proof,($record|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
& (Join-Path $PSScriptRoot 'Launch-AxoneBoundRuntimeControl.ps1')
if($LASTEXITCODE){exit $LASTEXITCODE}
