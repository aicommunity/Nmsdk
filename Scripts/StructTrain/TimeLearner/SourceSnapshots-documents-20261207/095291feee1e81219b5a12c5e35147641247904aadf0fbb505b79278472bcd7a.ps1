param([Parameter(Mandatory=$true)][string]$RequestPath)
$ErrorActionPreference='Stop'
$request=Get-Content -LiteralPath $RequestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($request.kind -ne 'timelearner_hidden_python_task' -or $request.schema_version -ne 1) {
    throw 'hidden_task_request_schema'
}
if ($request.task_name -notmatch '^TimeLearner-[A-Za-z0-9_-]{1,100}$' -or
    $request.maximum_wall_seconds -lt 1 -or $request.maximum_wall_seconds -gt 86400) {
    throw 'hidden_task_identity_or_wall_budget'
}
$python=Get-Item -LiteralPath $request.python_executable
$worker=Get-Item -LiteralPath $request.worker_script
$directory=Get-Item -LiteralPath $request.working_directory
if ($python.Name -ne 'python.exe' -or $worker.Extension -ne '.py' -or
    -not $directory.PSIsContainer -or
    (Get-FileHash -LiteralPath $worker.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ne $request.worker_sha256) {
    throw 'hidden_task_python_or_worker_binding'
}
$windowless=Get-Item -LiteralPath (Join-Path $python.DirectoryName 'pythonw.exe')
# Hidden in Task Scheduler controls task-list visibility, not the process window.
# A separate pythonw launcher retains the same installed Python and worker code.
$arguments='-B "'+$worker.FullName+'"'
if ($worker.FullName.Contains('"')) { throw 'hidden_task_invalid_worker_path' }
$service=New-Object -ComObject Schedule.Service
$service.Connect()
$folder=$service.GetFolder('\')
$definition=$service.NewTask(0)
$definition.RegistrationInfo.Description='Owned TimeLearner background Python controller; no console window'
$definition.Principal.UserId=$request.controller_user
$definition.Principal.LogonType=3
$definition.Principal.RunLevel=1
$definition.Settings.Enabled=$true
$definition.Settings.Hidden=$true
$definition.Settings.MultipleInstances=2
$definition.Settings.ExecutionTimeLimit='PT'+[string]$request.maximum_wall_seconds+'S'
$definition.Settings.DisallowStartIfOnBatteries=$false
$definition.Settings.StopIfGoingOnBatteries=$false
$action=$definition.Actions.Create(0)
$action.Path=$windowless.FullName
$action.Arguments=$arguments
$action.WorkingDirectory=$directory.FullName
# TASK_CREATE: fail on an existing name. Never replace a running task definition.
$registered=$folder.RegisterTaskDefinition($request.task_name,$definition,2,
    $request.controller_user,$null,3,$null)
if ($registered.Definition.Actions.Item(1).Path -ne $windowless.FullName) {
    throw 'hidden_task_action_readback'
}
$instance=$registered.Run($null)
[ordered]@{
    task_name=$registered.Name
    executable=$registered.Definition.Actions.Item(1).Path
    arguments=$registered.Definition.Actions.Item(1).Arguments
    instance_guid=$instance.InstanceGuid
    controller_console_expected=$false
    scientific_verdict=$null
} | ConvertTo-Json -Compress
