[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$root='6d672d96bee3cc0e0ed0d1794a9b192e39e8b386'
$sdk='C:\Projects\nmsdk-axone-sdks\6d672d96';$id='foundation-full-6d672d96-01'
$seal="$control\Seal-Server15Attempt-foundation-v2.py"
$sealSha='8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
$original="$control\Validate-Server15FoundationIntegration-v2.ps1"
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)){throw 'New control namespace required'}
New-Item -ItemType Directory -Path $output | Out-Null
$state=[ordered]@{kind='foundation_postprocessing_recovery';schema_version=1;complete=$false;finished=$false;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');status='validating_closed_native';
    native_models_replayed=$false;build_repeated=$false;original_controller_exit_reason='unknown';
    root_commit=$root;native_attempt_id=$id;closed_seals=@();analyses=@();
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
function Save-State {
    [IO.File]::WriteAllText("$output\state.json",($script:state | ConvertTo-Json -Depth 14),[Text.UTF8Encoding]::new($false))
}
function Verify-Pointer([string]$name) {
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$name\pointer.archive.json"
    if($LASTEXITCODE){throw "Readback failed: $name"}
}
function Close-Analysis([string]$folder,[string]$name,[int]$code) {
    if(!(Test-Path -LiteralPath "$folder\result.json")){throw "Analysis has no terminal record: $name"}
    Copy-Item -LiteralPath $original -Destination "$folder\controller-producer.ps1"
    Copy-Item -LiteralPath $PSCommandPath -Destination "$folder\postprocessing-recovery-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $folder --role analysis --seal-id $name
    if($LASTEXITCODE){throw "Analysis sealing failed: $name"}
    Verify-Pointer $name
    $p=Get-Content -LiteralPath "$data\Seals\$name\pointer.archive.json" -Raw | ConvertFrom-Json
    $script:state.analyses+=@{id=$name;exit_code=$code;analysis_complete=$p.status.analysis_complete};Save-State
    if($code -ne 0 -or $p.status.analysis_complete -ne $true){throw "Independent audit failed: $name"}
}
try {
    $v=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    $marker=Get-Content -LiteralPath "$data\archive.root.json" -Raw | ConvertFrom-Json
    if($v.FileSystem -ne 'NTFS' -or $v.VolumeSerialNumber -ne 'CC129017' -or $marker.archive_id -ne $archive -or
       $marker.authoritative_root -ne $data -or $marker.volume_serial -ne $v.VolumeSerialNumber){throw 'Storage identity changed'}
    if((Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $sealSha -or
       (Get-FileHash -LiteralPath $original).Hash -ne 'B85E1E4534F75AC8B0A90312B48168EE41E7130C75C402ADEE610C7422436CFA'){throw 'Frozen postprocessing producer changed'}
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another native/build process is active'}
    $controllers=Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object {
        $command=$_.CommandLine
        $encoded=[regex]::Match($command,'-EncodedCommand\s+([A-Za-z0-9+/=]+)')
        if($encoded.Success){$command=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($encoded.Groups[1].Value))}
        $_.ProcessId -ne $PID -and $command -match 'Validate-Server15FoundationIntegration-v2\.ps1'
    }
    if($controllers){throw 'Original foundation controller is still present'}
    foreach($suffix in @('source','passive','integration')){
        if(Test-Path -LiteralPath "$data\Experiments\$id-$suffix-analysis-01"){throw 'Existing analysis must be inspected, not overwritten'}
    }
    foreach($scope in @('smoke','full')){
        $name="foundation-$scope-6d672d96-01"
        $r=Get-Content -LiteralPath "$data\NativeChecks\$name\result.json" -Raw | ConvertFrom-Json
        $count=143;if($scope -eq 'smoke'){$count=1}
        if($r.complete -ne $true -or $r.native_checks_passed -ne $true -or $r.expected_cases -ne $count -or $r.source_commit -ne $root){throw 'Closed native result does not match the frozen attempt'}
    }
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1";Save-State
    $state.status='sealing_existing_closed_attempts';Save-State
    foreach($attempt in @(@{id='prepare-6d672d96-01';folder='Setup';role='setup'},
                         @{id='build-6d672d96-01';folder='Builds';role='build'},
                         @{id='foundation-smoke-6d672d96-01';folder='NativeChecks';role='native'},
                         @{id=$id;folder='NativeChecks';role='native'})){
        $existing=Test-Path -LiteralPath "$data\Seals\$($attempt.id)"
        if($existing){
            if(!(Test-Path -LiteralPath "$data\Seals\$($attempt.id)\pointer.archive.json")){throw 'Incomplete seal namespace must be inspected separately'}
        }else{
            & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\$($attempt.folder)\$($attempt.id)" --role $attempt.role --seal-id $attempt.id
            if($LASTEXITCODE){throw "Sealing failed: $($attempt.id)"}
        }
        Verify-Pointer $attempt.id;$state.closed_seals+=$attempt.id;Save-State
    }
    $p=Get-Content -LiteralPath "$data\Seals\$id\pointer.archive.json" -Raw | ConvertFrom-Json
    if($p.status.process_closure -ne 'bound_windows_job_closed' -or $p.status.process_evidence.runtime_provenance -ne 'loaded_files_captured' -or
       $p.status.process_evidence.cooperative_capture -ne 'completed' -or $p.status.native_checks_passed -ne $true){throw 'Native closure evidence is insufficient'}
    $helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
    $helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant();$gatePointer="$data\Seals\$id\pointer.archive.json"
    $state.status='auditing_existing_source_and_passive_data';Save-State
    $sourceOutput="$data\Experiments\$id-source-analysis-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15SourceBindingIntegration.py" `
        --combined-foundation --data-root $data --archive-id $archive --gate-pointer $gatePointer `
        --pilot-pointer "$data\Seals\managed-m4-pilot-full-ec479435-01\pointer.archive.json" `
        --dendritic-pointer "$data\Seals\passive-transfer-full-9db86b41-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha --output $sourceOutput
    Close-Analysis $sourceOutput "$id-source-analysis-01" $LASTEXITCODE
    $passiveOutput="$data\Experiments\$id-passive-analysis-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15PassiveTransfer.py" `
        --combined-foundation --data-root $data --archive-id $archive --gate-pointer $gatePointer `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha --output $passiveOutput
    Close-Analysis $passiveOutput "$id-passive-analysis-01" $LASTEXITCODE
    $state.status='auditing_foundation_join';Save-State;$joinOutput="$data\Experiments\$id-integration-analysis-01"
    & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15FoundationIntegration.py" `
        --data-root $data --archive-id $archive --gate-pointer $gatePointer `
        --source-analysis-pointer "$data\Seals\$id-source-analysis-01\pointer.archive.json" `
        --passive-analysis-pointer "$data\Seals\$id-passive-analysis-01\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha --output $joinOutput
    Close-Analysis $joinOutput "$id-integration-analysis-01" $LASTEXITCODE
    $state.complete=$true;$state.status='closed_native_and_all_three_audits_passed_without_model_replay'
}catch{$state.error=$_.Exception.Message;$state.status='stopped_without_retry'}
finally{$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.complete){exit 1}
