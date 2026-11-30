[CmdletBinding()]
param([Parameter(Mandatory=$true)][int]$WorkerProcessId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$recipe="$control\closed-engineering-figures-v20.json"
$renderer="$control\Render-Server15ClosedEngineeringStages-v4.ps1"
if((Get-FileHash -LiteralPath $recipe).Hash -ne '0D30C6C42AEB31F36D4B8B5B268C29805D5CCE4276A8C26F9F1487AE27178A14'){throw 'Published figure recipe changed'}
if((Get-FileHash -LiteralPath $renderer).Hash -ne '0B9EDB04CB65849989BD00F1C1979F0C12B6FF5B964AF6DFEDDF70A465350C68'){throw 'Figure renderer changed'}
$worker=Get-CimInstance Win32_Process -Filter "ProcessId=$WorkerProcessId"
if(!$worker -or $worker.Name -ne 'powershell.exe' -or $worker.CommandLine -notmatch '-EncodedCommand\s+([A-Za-z0-9+/=]+)'){throw 'An existing validation controller must be bound'}
$decoded=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))
if(!$decoded.Contains("& `$p -RootCommit '2a777eb2880248fb6ae88e23d877af3733ae3f7e'") -or
   !$decoded.Contains('Validate-Server15SourceBindingIntegration-v2.ps1')){throw 'Unexpected preceding validation controller'}
$evidence="$data\Setup\passive-transfer-figures-after-binding-02"
if(Test-Path -LiteralPath $evidence){throw 'Fresh continuation evidence required'}
$null=New-Item -ItemType Directory -Path $evidence
$state=[ordered]@{kind='passive_transfer_figure_continuation';schema_version=1;complete=$false;
    started_utc=[DateTime]::UtcNow.ToString('o');pid=$PID;worker_pid=$WorkerProcessId;
    worker_created_utc=$worker.CreationDate.ToUniversalTime().ToString('o');
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    recipe_sha256=(Get-FileHash -LiteralPath $recipe).Hash.ToLowerInvariant();
    source_binding_acceptance_claimed=$false;visual_review_complete=$false;model_executed=$false}
$utf8=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText("$evidence\invocation.json",($state|ConvertTo-Json -Depth 8),$utf8)
Copy-Item -LiteralPath $PSCommandPath -Destination "$evidence\controller.ps1"
try{
    $deadline=[DateTime]::UtcNow.AddHours(3)
    while($true){
        $current=Get-CimInstance Win32_Process -Filter "ProcessId=$WorkerProcessId"
        if(!$current -or $current.CreationDate -ne $worker.CreationDate){break}
        if($current.CommandLine -ne $worker.CommandLine){throw 'Bound worker command changed'}
        if([DateTime]::UtcNow -ge $deadline){throw 'Continuation wait exceeded three hours; no renderer started'}
        Start-Sleep -Seconds 10
    }
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'A native/build process remains; no overlapping render was started'}
    $state.worker_closed_utc=[DateTime]::UtcNow.ToString('o')
    & $renderer -RecipeFile 'closed-engineering-figures-v20.json'
    if(!$?){throw 'Revised passive transfer figure renderer failed'}
    $state.complete=$true
}catch{$state.error=$_.Exception.Message}
finally{
    $state.finished_utc=[DateTime]::UtcNow.ToString('o')
    [IO.File]::WriteAllText("$evidence\result.json",($state|ConvertTo-Json -Depth 8),$utf8)
}
if(!$state.complete){throw $state.error}
