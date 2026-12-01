[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$MainControllerSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$FollowupControllerSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$seal="$control\Seal-Server15Attempt-local-m4-foundation-v3.py"
if((Get-FileHash -LiteralPath $seal).Hash -ne '4BFACCB99DA3EB1CE7A5EB99D76E44033687D0A11135EDF43815E15447D34FCE'){throw 'Old archive adapter changed'}
foreach($name in @('post-foundation-sequence','main-axone-admission-sequence','main-followup-admission-sequence')){
    $old=Get-Content -LiteralPath "$control\$name-01\state.json" -Raw|ConvertFrom-Json
    if($old.finished -ne $true -or $old.complete -ne $false -or $old.native_controller_started -eq $true -or
       ($null -ne $old.stages -and @($old.stages).Count -gt 0)){
        throw 'Previous queue did not stop before starting scientific/build work'
    }
    if(Get-CimInstance Win32_Process -Filter "ProcessId=$($old.process_id)"){throw 'Previous queue process is still active'}
}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'"|
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'An axon native/build process is active'}
foreach($short in @('f86f527e','8bc08af9','4fcba71c','56a2e2ef')){
    foreach($path in @("C:\Projects\nmsdk-axone-sdks\$short","C:\Projects\nmsdk-axone-builds\$short-release-01","$data\Setup\prepare-$short-01")){
        if(Test-Path -LiteralPath $path){throw 'Existing scientific/build attempt must be inspected separately'}
    }
}
$pointer="$data\Seals\foundation-full-6d672d96-01-integration-analysis-01\pointer.archive.json"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer $pointer
if($LASTEXITCODE){throw 'Reviewed foundation readback did not pass'}
if((Get-Content -LiteralPath $pointer -Raw|ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Foundation audit not passed'}
$steps=@(
    @{name='post-foundation-sequence';script='Run-Server15PostFoundation-db9baee0-v1.ps1';hash='b6bc2bf6c21853c5748d2d45f52621dffd11fadb43e30bae345cab40c7cad9e6';root=''},
    @{name='main-axone-admission-sequence';script='Validate-Server15MainAxoneAdmission-sequence02-v2.ps1';hash=$MainControllerSha256;root='4fcba71cc677c04eb3eaba8c8c6ea5996b4d76ef'},
    @{name='main-followup-admission-sequence';script='Validate-Server15FollowupAdmission-sequence02-v2.ps1';hash=$FollowupControllerSha256;root='56a2e2efd062f4aeb34d2f28f63d2f113faf4efa'}
)
foreach($step in $steps){
    if((Get-FileHash -LiteralPath "$control\$($step.script)").Hash.ToLowerInvariant() -ne $step.hash){throw 'Published queue producer changed'}
    foreach($path in @("$control\$($step.name)-02","$control\$($step.name)-02.log","$control\$($step.name)-validation-02")){
        if(Test-Path -LiteralPath $path){throw 'New queue or validation namespace already exists'}
    }
}
foreach($step in $steps){
    $arguments=@{OutputDirectory="$control\$($step.name)-validation-02";ValidateOnly=$true}
    if($step.root){$arguments.RootCommit=$step.root}
    & "$control\$($step.script)" @arguments
    if(!$?){throw 'Recovered queue ValidateOnly failed'}
    $v=Get-Content -LiteralPath "$control\$($step.name)-validation-02\state.json" -Raw|ConvertFrom-Json
    if($v.validation_complete -ne $true){throw 'Recovered queue validation has no positive result'}
}
$receiptPath="$control\recovered-sequences-launch-02.json"
if(Test-Path -LiteralPath $receiptPath){throw 'Launch receipt already exists'}
$launches=@()
foreach($step in $steps){
    $script="$control\$($step.script)";$stem="$control\$($step.name)-02";$rootArgument=''
    if($step.root){$rootArgument=" -RootCommit '$($step.root)'"}
    $body="`$ErrorActionPreference='Stop';`$ProgressPreference='SilentlyContinue';`$env:GIT_CONFIG_COUNT='2';`$env:GIT_CONFIG_KEY_0='gc.auto';`$env:GIT_CONFIG_VALUE_0='0';`$env:GIT_CONFIG_KEY_1='maintenance.auto';`$env:GIT_CONFIG_VALUE_1='false'; & '$script'$rootArgument -OutputDirectory '$stem' *> '$stem.log'; exit `$LASTEXITCODE"
    $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($body))
    $p=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine="C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -EncodedCommand $encoded"}
    if($p.ReturnValue -ne 0){throw 'Queue process creation failed; inspect previously created processes before another action'}
    $launches+=@{name=$step.name;process_id=$p.ProcessId;script=$script;producer_sha256=$step.hash;root_commit=$step.root;output=$stem;wrapper=$body}
    $receipt=[ordered]@{kind='recovered_server15_sequences_launch';schema_version=1;source_root_commit=$SourceRootCommit;
        launcher_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();recorded_utc=[DateTime]::UtcNow.ToString('o');
        previous_queues_preserved=$true;previous_queues_started_no_native_work=$true;new_native_attempts_replayed=$false;launches=$launches}
    [IO.File]::WriteAllText($receiptPath,($receipt|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
}
$launches|ForEach-Object {[pscustomobject]@{name=$_.name;process_id=$_.process_id;output=$_.output}}|ConvertTo-Json -Compress
