[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [switch]$ValidateOnly
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith($control+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)){
    throw 'A new control output namespace is required'
}
New-Item -ItemType Directory -Path $output | Out-Null
$state=[ordered]@{kind='axone_main_admission_execution';schema_version=1;root_commit=$RootCommit;
    process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');finished=$false;complete=$false;
    status='validating';validation_only=$ValidateOnly.IsPresent;validation_complete=$false;
    native_controller_started=$false;model_training_allowed=$false;
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
function Save-State {
    [IO.File]::WriteAllText("$output\state.json",($script:state | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
}
function Assert-Data {
    $volume=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
    $marker=Get-Content -LiteralPath "$data\archive.root.json" -Raw | ConvertFrom-Json
    if($volume.FileSystem -ne 'NTFS' -or $volume.VolumeSerialNumber -ne 'CC129017' -or
       $marker.archive_id -ne $archive -or $marker.volume_serial -ne $volume.VolumeSerialNumber -or
       $marker.authoritative_root -ne $data){throw 'Declared data root or volume changed'}
}
function Assert-NoNative {
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another axon native/build process is active'}
}
try {
    Assert-Data
    $native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-dendritic-policy-v1.py"
    if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
    if((Get-FileHash -LiteralPath $seal).Hash -ne 'E958206F26A4F2969B615EBE2EEC933CE6EE8CD3A273DB548EB450305AAD9C83'){throw 'Archive adapter changed'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1";Save-State
    if($ValidateOnly){$state.validation_complete=$true;$state.status='validated_without_execution';return}
    $state.status='waiting_for_post_foundation_sequence';Save-State
    $predecessor="$control\post-foundation-sequence-02\state.json";$deadline=[DateTime]::UtcNow.AddHours(18)
    while($true){
        Assert-Data
        $prior=$null
        try{$prior=Get-Content -LiteralPath $predecessor -Raw | ConvertFrom-Json}catch{}
        if($prior -and $prior.finished -eq $true){break}
        if($prior -and $prior.process_id){
            $owner=Get-CimInstance Win32_Process -Filter "ProcessId=$($prior.process_id)"
            if(!$owner){throw 'Predecessor handle is missing with no terminal state; inspect it without restarting native work'}
        }
        if([DateTime]::UtcNow -ge $deadline){throw 'Eighteen-hour predecessor wait expired; no admission build was started'}
        Start-Sleep -Seconds 30
    }
    $state.predecessor_terminal_status=$prior.status;Save-State;Assert-NoNative
    foreach($id in @('foundation-full-6d672d96-01-integration-analysis-01','dendritic-policy-full-8bc08af9-01-analysis-01')){
        $pointer="$data\Seals\$id\pointer.archive.json"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
        if($LASTEXITCODE){throw 'Required independent audit readback failed'}
        if((Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Required independent audit did not pass'}
    }
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the admission build'}
    $state.status='running_bounded_admission';$state.native_controller_started=$true;Save-State
    & $native -RootCommit $RootCommit -StudyId 'main-axone-admission' -ProtocolFile 'P4-main-axone-admission-v1.json' `
        -SmokeCase 'P4MainPlan.AdmitsCanonicalNs' `
        -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj') `
        -WallSeconds 900 -MemoryBytes 2147483648 `
        -PrerequisiteAnalysisId 'dendritic-policy-full-8bc08af9-01-analysis-01' `
        -PrerequisiteNativeGateId 'common-conditions-full-89d084b1-01' `
        -RootBranch 'work/axone_timelearner/22-main-axone-adapter' -ModuleWorkBranch 'work/axone_timelearner/22-main-axone-adapter' `
        -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
    if(!$?){throw 'Admission native controller failed'}
    $short=$RootCommit.Substring(0,8);$gateId="main-axone-admission-full-$short-01"
    $pointer="$data\Seals\$gateId\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Admission native archive readback failed'}
    $result=Get-Content -LiteralPath "$data\NativeChecks\$gateId\result.json" -Raw | ConvertFrom-Json
    if($result.expected_cases -ne 9 -or $result.native_checks_passed -ne $true){throw 'Full declaration admission did not pass all nine cases'}
    $state.native_gate_id=$gateId;$state.complete=$true;$state.status='declaration_admission_passed_training_not_started'
} catch {
    $state.error=$_.Exception.Message;$state.status='stopped_without_retry'
} finally {
    $state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
}
if(!$state.complete){exit 1}
