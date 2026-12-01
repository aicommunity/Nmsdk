[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$OutputDirectory,[switch]$ValidateOnly)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)){
    throw 'A new explicit control output namespace is required'
}
New-Item -ItemType Directory -Path $output | Out-Null
$state=[ordered]@{kind='axone_post_foundation_sequence';schema_version=1;finished=$false;complete=$false;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');status='waiting_for_foundation';
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();stages=@();
    foundation_analysis='foundation-full-6d672d96-01-integration-analysis-01';
    retries_allowed=$false;main_matrix_execution_allowed=$false;
    validation_only=$ValidateOnly.IsPresent;validation_complete=$false}
function Save-State {
    [IO.File]::WriteAllText("$output\state.json",($script:state | ConvertTo-Json -Depth 20),[Text.UTF8Encoding]::new($false))
}
function Assert-DataRoot {
    $volume=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    if($volume.FileSystem -ne 'NTFS' -or $volume.VolumeSerialNumber -ne 'CC129017'){throw 'Declared data volume changed'}
    $marker=Get-Content -LiteralPath "$data\archive.root.json" -Raw | ConvertFrom-Json
    if($marker.kind -ne 'nmsdk_axone_timelearner_data_root' -or $marker.archive_id -ne $archive -or
       $marker.volume_serial -ne $volume.VolumeSerialNumber -or $marker.authoritative_root -ne $data){
        throw 'Declared archive marker changed'
    }
}
function Assert-Hash([string]$Path,[string]$Expected) {
    if((Get-FileHash -LiteralPath $Path).Hash -ne $Expected){throw "Published controller changed: $Path"}
}
function Assert-NoNative {
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'An axon build or native process is still active'}
}
$seal="$control\Seal-Server15Attempt-local-m4-foundation-v3.py"
$sealSha='4bfaccb99da3eb1ce7a5eb99d76e44033687d0a11135edf43815e15447d34fce'
$steps=@(
    @{id='local-m4';root='f86f527e85da25524032f8d880b27d33019f5eb2';
      controller='Validate-Server15LocalM4Study-foundation-v3.ps1';
      controller_sha256='ff591706dfb55fa3b30f089580bd0ce9d0844bc830e12ce9e7021c93066097cb';
      seal_filename='Seal-Server15Attempt-local-m4-foundation-v3.py';
      seal_sha256=$sealSha;analysis='local-m4-full-f86f527e-01-analysis-01'},
    @{id='dendritic-policy';root='8bc08af90c0339d3c346f2f76152feaca9ff3eb3';
      controller='Validate-Server15DendriticPolicy-v1.ps1';
      controller_sha256='1fd4a5762cdb316ddf53b57ece434669a705bc1beeb6268670093dfb7c484d7e';
      seal_filename='Seal-Server15Attempt-dendritic-policy-v1.py';
      seal_sha256='e958206f26a4f2969b615ebe2eec933ce6ee8cd3a273db548eb450305aad9c83';
      analysis='dendritic-policy-full-8bc08af9-01-analysis-01'}
)
try {
    Assert-DataRoot;Assert-Hash $seal $sealSha
    foreach($step in $steps){
        Assert-Hash "$control\$($step.controller)" $step.controller_sha256
        Assert-Hash "$control\$($step.seal_filename)" $step.seal_sha256
    }
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    Save-State
    if($ValidateOnly){$state.validation_complete=$true;$state.status='validated_without_execution';return}
    $foundation="$data\Seals\$($state.foundation_analysis)\pointer.archive.json"
    $native="$data\Seals\foundation-full-6d672d96-01\pointer.archive.json"
    $deadline=[DateTime]::UtcNow.AddHours(6)
    while(!(Test-Path -LiteralPath $foundation)){
        Assert-DataRoot
        if(Test-Path -LiteralPath $native){
            $closed=Get-Content -LiteralPath $native -Raw | ConvertFrom-Json
            if($closed.status.native_checks_passed -ne $true){throw 'Foundation native checks failed; dependent work was not started'}
        }
        if([DateTime]::UtcNow -ge $deadline){throw 'Six-hour prerequisite wait expired; no dependent native work was started'}
        Start-Sleep -Seconds 30
    }
    $closed=Get-Content -LiteralPath $foundation -Raw | ConvertFrom-Json
    if($closed.status.analysis_complete -ne $true){throw 'Foundation independent audit failed; dependent work was not started'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $foundation
    if($LASTEXITCODE){throw 'Foundation independent archive readback failed'}
    $state.foundation_verified_utc=[DateTime]::UtcNow.ToString('o');Save-State
    foreach($step in $steps){
        Assert-DataRoot;Assert-NoNative
        $entry=[ordered]@{id=$step.id;root_commit=$step.root;controller=$step.controller;
            controller_sha256=$step.controller_sha256;analysis_id=$step.analysis;
            started_utc=[DateTime]::UtcNow.ToString('o');started_controller=$false;complete=$false}
        $state.stages+=,$entry;$state.status='running_'+$step.id;Save-State
        try {
            $pointer="$data\Seals\$($step.analysis)\pointer.archive.json"
            if(!(Test-Path -LiteralPath $pointer)){
                Assert-Hash "$control\$($step.controller)" $step.controller_sha256
                $entry.started_controller=$true;Save-State
                & "$control\$($step.controller)" -RootCommit $step.root -SealSha256 $step.seal_sha256
                if(!$?){throw 'Bounded stage controller failed'}
            } else {$entry.reused_closed_analysis=$true}
            & $python -I -S -B "$control\$($step.seal_filename)" --data-root $data --archive-id $archive --verify-pointer $pointer
            if($LASTEXITCODE){throw 'Stage analysis readback failed'}
            $result=Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json
            if($result.status.analysis_complete -ne $true){throw 'Stage independent audit failed'}
            $entry.complete=$true
        } catch {
            $entry.error=$_.Exception.Message
        }
        # A failed, closed stage does not suppress the independent next stage.
        # Never overlap it with surviving native/build processes or retry it.
        Assert-NoNative
        $entry.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
    }
    $state.complete=(@($state.stages | Where-Object {!$_.complete}).Count -eq 0)
    $state.status=if($state.complete){'all_stage_audits_passed'}else{'closed_with_stage_failures'}
} catch {
    $state.error=$_.Exception.Message;$state.status='stopped_without_retry'
} finally {
    $state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
}
if(!$state.complete){exit 1}
