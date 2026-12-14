[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9-]+$')][string]$TrainingNativeId,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9-]+$')][string]$TrainingAnalysisId
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-local-m4-evaluation-v4.py"
if((Get-FileHash -LiteralPath $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'Declared evaluation archive adapter changed'}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'An axon native/build process is active; no evaluation build or model was started'}
foreach($id in @($TrainingNativeId,$TrainingAnalysisId)){
    $pointer="$data\Seals\$id\pointer.archive.json"
    if(!(Test-Path -LiteralPath $pointer)){throw 'A training prerequisite has not closed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Training prerequisite readback failed'}
}
$parentNative=Get-Content -LiteralPath "$data\Seals\$TrainingNativeId\pointer.archive.json" -Raw | ConvertFrom-Json
$parentAudit=Get-Content -LiteralPath "$data\Seals\$TrainingAnalysisId\pointer.archive.json" -Raw | ConvertFrom-Json
if($parentNative.status.native_checks_passed -ne $true -or $parentAudit.status.analysis_complete -ne $true){throw 'Audited training data required'}
# Read only Git objects here: reject an unbound source declaration before any
# SDK checkout, object compilation or scientific process is started.
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$repo='C:\Projects\nmsdk-axone-timelearner';$branch='work/axone_timelearner/19-local-m4-foundation'
& $git -C $repo fetch --no-recurse-submodules origin $branch
if($LASTEXITCODE){throw 'Evaluation source fetch failed'}
& $git -C "$repo\Bin" fetch --no-recurse-submodules origin $branch
if($LASTEXITCODE){throw 'Evaluation input fetch failed'}
$binTree=& $git -C $repo ls-tree $RootCommit Bin
if($LASTEXITCODE -or !$binTree){throw 'Root commit has no Bin identity'}
$binCommit=($binTree -split '\s+')[2]
$protocolPath='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-local-m4-evaluation-v4.json'
$protocolRaw=& $git -C "$repo\Bin" show "${binCommit}:$protocolPath"
if($LASTEXITCODE){throw 'Runnable evaluation contract must be published; the source-only declaration cannot execute'}
$protocol=($protocolRaw -join "`n") | ConvertFrom-Json
if($protocol.kind -ne 'axone_local_m4_evaluation_contract' -or $protocol.model_execution_allowed -ne $true -or
    $protocol.parent_native_manifest_sha256 -ne $parentNative.manifest.sha256 -or
    $protocol.parent_analysis_manifest_sha256 -ne $parentAudit.manifest.sha256){throw 'Runnable contract is not bound to the selected closed training'}
$inputPath='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/local-m4-evaluation-v1/training-inputs.json'
$inputRaw=& $git -C "$repo\Bin" show "${binCommit}:$inputPath"
if($LASTEXITCODE){throw 'Bound training inputs must be committed before execution'}
$inputs=($inputRaw -join "`n") | ConvertFrom-Json
if($inputs.cases.Count -ne 11 -or $inputs.native_manifest_sha256 -ne $parentNative.manifest.sha256 -or
    $inputs.analysis_manifest_sha256 -ne $parentAudit.manifest.sha256){throw 'Committed training input binding changed'}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before the 4 GiB native group'}
& $native -RootCommit $RootCommit -StudyId 'local-m4-evaluation' -ProtocolFile 'P6-local-m4-evaluation-v4.json' `
    -SmokeCase 'AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj') `
    -WallSeconds 21600 -MemoryBytes 4294967296 -PrerequisiteAnalysisId $TrainingAnalysisId -PrerequisiteNativeGateId $TrainingNativeId `
    -RootBranch $branch -ModuleWorkBranch $branch `
    -InitializerFile 'Initialize-Server15-managed-v3.ps1' -InitializerSha256 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'
if(!$?){throw 'Local M4 evaluation native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short";$id="local-m4-evaluation-full-$short-01"
$output="$data\Experiments\$id-analysis-01";$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15LocalM4Evaluation.py" `
    --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
    --gate-helper $helper --gate-helper-sha256 (Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Independent evaluation audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Evaluation audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Evaluation audit readback failed'}
if($analysisExit){throw 'Independent evaluation audit failed; all original model data preserved'}
