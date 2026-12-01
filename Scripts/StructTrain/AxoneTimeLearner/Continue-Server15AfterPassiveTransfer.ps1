[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9][a-z0-9-]{1,63}$')][string]$AttemptId
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$attempt=Join-Path "$data\Setup" $AttemptId
if(Test-Path -LiteralPath $attempt){throw 'A fresh continuation identity is required'}
New-Item -ItemType Directory -Path $attempt | Out-Null
function Write-NewJson([string]$name,$value){
    $raw=[Text.UTF8Encoding]::new($false).GetBytes(($value|ConvertTo-Json -Depth 12)+"`n")
    $stream=[IO.File]::Open((Join-Path $attempt $name),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    try{$stream.Write($raw,0,$raw.Length);$stream.Flush()}finally{$stream.Dispose()}
}
function Read-ReadyJson([string]$path){
    if(!(Test-Path -LiteralPath $path)){return $null}
    try{return Get-Content -LiteralPath $path -Raw | ConvertFrom-Json}catch{return $null}
}
function Check-Hash([string]$path,[string]$expected){
    if((Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $expected){throw "Continuation dependency changed: $path"}
}
$seal="$control\Seal-Server15Attempt-source-binding-v1.py"
$renderer="$control\Render-Server15ClosedEngineeringStages-v4.ps1"
$validator="$control\Validate-Server15SourceBindingIntegration-v1.ps1"
$nativeId='passive-transfer-full-9db86b41-01';$analysisId="$nativeId-analysis-01"
$nativePointer="$data\Seals\$nativeId\pointer.archive.json"
$analysisPointer="$data\Seals\$analysisId\pointer.archive.json"
$state=@{kind='axone_server15_ordered_continuation';schema_version=1;complete=$false;root_commit=$RootCommit;
    started_utc=[DateTime]::UtcNow.ToString('o');pid=$PID;phase='waiting_for_passive_transfer';
    prerequisite_native=$nativeId;prerequisite_analysis=$analysisId;visual_qa_complete=$false;
    source_binding_validation_succeeded=$false;native_controller_invoked=$false;
    producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
Copy-Item -LiteralPath $PSCommandPath -Destination "$attempt\controller-producer.ps1"
Write-NewJson 'invocation.json' $state
try{
    Check-Hash $seal $SealSha256
    Check-Hash $renderer '0b9edb04cb65849989bd00f1c1979f0c12b6ff5b964af6dfeddf70a465350c68'
    Check-Hash $validator '05be5e6522486a425940660e994f161fd93ccd341a22fa473495bbb794eeb493'
    Check-Hash "$control\closed-engineering-figures-v19.json" '9f9337deefc5bb9f4ebc18af859f4cb69e5bb33a084ce1c5f386608a8169fa2f'
    $deadline=[DateTime]::UtcNow.AddHours(6)
    while($true){
        $native=Read-ReadyJson "$data\NativeChecks\$nativeId\result.json"
        if($native -and ($native.complete -eq $true -or $native.error) -and $native.native_checks_passed -ne $true){
            throw 'P3 native attempt failed; no rendering, build or replacement calculation was started'
        }
        $np=Read-ReadyJson $nativePointer;$ap=Read-ReadyJson $analysisPointer
        $audit=Read-ReadyJson "$data\Experiments\$analysisId\result.json"
        if($audit -and $audit.analysis_complete -ne $true){throw 'P3 independent analysis ended unsuccessfully'}
        if($np -and $np.status.native_checks_passed -ne $true){throw 'P3 native seal reports failure'}
        if($ap -and $ap.status.analysis_complete -ne $true){throw 'P3 independent analysis failed'}
        if($np -and $ap){break}
        if([DateTime]::UtcNow -gt $deadline){throw 'P3 did not close within this continuation wait'}
        Start-Sleep -Seconds 20
    }
    foreach($pointer in @($nativePointer,$analysisPointer)){
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
        if($LASTEXITCODE){throw 'P3 prerequisite integrity failed'}
    }
    $np=Get-Content -LiteralPath $nativePointer -Raw | ConvertFrom-Json
    $ap=Get-Content -LiteralPath $analysisPointer -Raw | ConvertFrom-Json
    $native=Get-Content -LiteralPath "$data\NativeChecks\$nativeId\result.json" -Raw | ConvertFrom-Json
    $analysis=Get-Content -LiteralPath "$data\Experiments\$analysisId\result.json" -Raw | ConvertFrom-Json
    if($np.status.process_closure -ne 'bound_windows_job_closed' -or $np.status.validity -ne 'valid' -or
       $np.status.process_evidence.runtime_provenance -ne 'loaded_files_captured' -or
       $np.status.process_evidence.cooperative_capture -ne 'completed' -or $native.expected_cases -ne 36 -or
       $native.source_commit -ne '9db86b414e900878efb9d8de376d986e8d8aedd5' -or
       $analysis.kind -ne 'passive_dendritic_transfer_analysis' -or $analysis.analysis_complete -ne $true){
        throw 'P3 prerequisite does not prove the declared complete captured group'
    }
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'Another native/build process is active; continuation did not bypass it'}
    $state.phase='rendering_passive_transfer';$state.native_manifest_sha256=$np.manifest.sha256;$state.analysis_manifest_sha256=$ap.manifest.sha256
    Write-NewJson 'prerequisite-accepted.json' $state
    if(Test-Path -LiteralPath "$data\Experiments\$nativeId-figures-01"){throw 'P3 figure attempt already exists; do not overwrite it'}
    Check-Hash $renderer '0b9edb04cb65849989bd00f1c1979f0c12b6ff5b964af6dfeddf70a465350c68'
    Check-Hash "$control\closed-engineering-figures-v19.json" '9f9337deefc5bb9f4ebc18af859f4cb69e5bb33a084ce1c5f386608a8169fa2f'
    & $renderer -RecipeFile 'closed-engineering-figures-v19.json'
    if(!$? -or $LASTEXITCODE){throw 'P3 rendering failed; no source/binding validation was started'}
    $figures=Get-Content -LiteralPath "$data\Seals\$nativeId-figures-01\pointer.archive.json" -Raw | ConvertFrom-Json
    if($figures.status.analysis_complete -ne $true){throw 'P3 figure output is incomplete'}
    $state.phase='source_binding_validation';$state.figure_manifest_sha256=$figures.manifest.sha256
    Write-NewJson 'figures-closed.json' $state
    Check-Hash $seal $SealSha256
    Check-Hash $validator '05be5e6522486a425940660e994f161fd93ccd341a22fa473495bbb794eeb493'
    $state.native_controller_invoked=$true
    & $validator -RootCommit $RootCommit -SealSha256 $SealSha256
    if(!$? -or $LASTEXITCODE){throw 'Joint source/binding validation failed; inspect its preserved attempts'}
    $state.source_binding_validation_succeeded=$true;$state.phase='closed';$state.complete=$true
}catch{
    $state.error=$_.Exception.Message;$state.error_detail=($_|Out-String)
}finally{
    $state.finished_utc=[DateTime]::UtcNow.ToString('o');Write-NewJson 'result.json' $state
}
if(!$state.complete){throw $state.error}
