[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9-]{1,63}$')][string]$StudyId,
    [Parameter(Mandatory=$true)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]*\.json$')][string]$ProtocolFile,
    [Parameter(Mandatory=$true)][string]$SmokeCase,
    [Parameter(Mandatory=$true)][string[]]$PreflightTargets,
    [ValidateRange(1,86400)][int]$WallSeconds=10800,
    [ValidateRange(2147483648,17179869184)][long]$MemoryBytes=2147483648,
    [string]$PrerequisiteAnalysisId='ideal-receiver-full-9784afe3-01-analysis-01',
    [string]$PrerequisiteNativeGateId='',
    [ValidatePattern('^work/axone_timelearner/[a-z0-9-]+$')][string]$RootBranch='work/axone_timelearner/02-server-validation',
    [ValidatePattern('^work/axone_timelearner/[a-z0-9-]+$')][string]$ModuleWorkBranch='work/axone_timelearner/01-axon-lifecycle',
    [ValidatePattern('^[A-Za-z0-9-]+\.ps1$')][string]$InitializerFile='Initialize-Server15-922da286.ps1',
    [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$InitializerSha256='3B970F9C58A351A122BB5C64154D56804E59A2418DD9A93BD04E68FEC97AC43D'
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01"
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$initializer=Join-Path 'C:\Projects\nmsdk-axone-control' $InitializerFile
$seal='C:\Projects\nmsdk-axone-control\Seal-Server15Attempt-profile-v8.py'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
if((Get-FileHash -LiteralPath $initializer -Algorithm SHA256).Hash -ne $InitializerSha256){throw 'Initializer changed'}
if((Get-FileHash -LiteralPath $seal -Algorithm SHA256).Hash -ne 'C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'){throw 'Archive adapter changed'}
if(!$SmokeCase -or !$PreflightTargets.Count){throw 'An exact smoke case and object preflight are required'}
if($PrerequisiteAnalysisId){
    if($PrerequisiteAnalysisId -notmatch '^[a-z0-9-]+$'){throw 'Invalid prerequisite identity'}
    $deadline=[DateTime]::UtcNow.AddHours(4)
    while(!(Test-Path -LiteralPath "$data\Seals\$PrerequisiteAnalysisId\pointer.archive.json")){
        if([DateTime]::UtcNow -gt $deadline){throw 'Prerequisite analysis has not closed'}
        Start-Sleep -Seconds 5
    }
    $prerequisite=Get-Content -LiteralPath "$data\Experiments\$PrerequisiteAnalysisId\result.json" -Raw | ConvertFrom-Json
    if($prerequisite.analysis_complete -ne $true){throw 'Prerequisite analysis failed; inspect preserved evidence before further execution'}
}
if($PrerequisiteNativeGateId){
    if($PrerequisiteNativeGateId -notmatch '^[a-z0-9-]+$'){throw 'Invalid native prerequisite identity'}
    $deadline=[DateTime]::UtcNow.AddHours(4)
    $nativePointer="$data\Seals\$PrerequisiteNativeGateId\pointer.archive.json"
    while(!(Test-Path -LiteralPath $nativePointer)){
        if([DateTime]::UtcNow -gt $deadline){throw 'Prerequisite native gate has not closed'}
        Start-Sleep -Seconds 5
    }
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $nativePointer
    if($LASTEXITCODE){throw 'Prerequisite native readback failed'}
    $pointer=Get-Content -LiteralPath $nativePointer -Raw | ConvertFrom-Json
    if($pointer.attempt_relative -ne "NativeChecks/$PrerequisiteNativeGateId" -or
       $pointer.status.role -ne 'native' -or $pointer.status.validity -ne 'valid' -or
       $pointer.status.native_checks_passed -ne $true -or $pointer.status.process_closure -ne 'bound_windows_job_closed' -or
       $pointer.status.process_evidence.runtime_provenance -ne 'loaded_files_captured' -or
       $pointer.status.process_evidence.cooperative_capture -ne 'completed'){
        throw 'Prerequisite native evidence failed; inspect preserved attempt before further execution'
    }
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$setup="$data\Setup\prepare-$short-01"
$initArguments=@{RootCommit=$RootCommit;CloneRoot=$sdk;EvidenceRoot=$setup;ExpectedVolumeSerial='CC129017';RootBranch=$RootBranch}
if($InitializerFile -ne 'Initialize-Server15-922da286.ps1'){$initArguments.ModuleWorkBranch=$ModuleWorkBranch}
elseif($ModuleWorkBranch -ne 'work/axone_timelearner/01-axon-lifecycle'){throw 'Legacy initializer does not support the declared module branch'}
& $initializer @initArguments
if($LASTEXITCODE){throw 'Source initialization failed'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1" -ErrorAction Stop
@{kind='axone_native_study_validation_invocation';schema_version=1;root_commit=$RootCommit;study_id=$StudyId;
  protocol_file=$ProtocolFile;smoke_case=$SmokeCase;preflight_targets=$PreflightTargets;wall_seconds=$WallSeconds;memory_bytes=$MemoryBytes;
  prerequisite_analysis=$PrerequisiteAnalysisId;prerequisite_native_gate=$PrerequisiteNativeGateId;
  root_branch=$RootBranch;module_work_branch=$ModuleWorkBranch;initializer_file=$InitializerFile;initializer_sha256=$InitializerSha256;
  producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash;
  data_root=$data;source_root=$sdk;runtime=$runtime;build=$build;started_utc=[DateTime]::UtcNow.ToString('o')} |
  ConvertTo-Json -Depth 5 | Set-Content -LiteralPath "$setup\controller-invocation.json" -Encoding UTF8
& "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
  -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
  -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
  -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
  -EvidenceRoot "$data\Builds\build-$short-01" -PythonExecutable $python -Jobs 6 -PreflightTargets $PreflightTargets
if($LASTEXITCODE){throw 'Build failed; preserve this attempt before a fresh correction'}
$attempts=@(@{id="prepare-$short-01";folder='Setup';role='setup'},@{id="build-$short-01";folder='Builds';role='build'})
$failed=@()
foreach($scope in @('smoke','full')){
    $id="$StudyId-$scope-$short-01"
    $arguments=@('-I','-S','-B',"$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py",
      '--source-root',$sdk,'--runtime',$runtime,'--cache',"$build\CMakeCache.txt",'--protocol',
      "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$ProtocolFile",
      '--data-root',$data,'--output',"$data\NativeChecks\$id",'--archive-id',$archive,'--expected-root-commit',$RootCommit,
      '--partition','all','--wall-seconds',"$WallSeconds",'--memory-bytes',"$MemoryBytes")
    if($scope -eq 'smoke'){$arguments+=@('--case-id',$SmokeCase)}
    & $python @arguments
    $passed=($LASTEXITCODE -eq 0);$attempts+=@{id=$id;folder='NativeChecks';role='native'}
    if(!$passed){$failed+=$id;break}
}
foreach($attempt in $attempts){
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\$($attempt.folder)\$($attempt.id)" --role $attempt.role --seal-id $attempt.id
    if($LASTEXITCODE){throw "Sealing failed: $($attempt.id)"}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($attempt.id)\pointer.archive.json"
    if($LASTEXITCODE){throw "Readback failed: $($attempt.id)"}
}
if($failed.Count){throw ('Native failures preserved: '+($failed -join ', '))}
