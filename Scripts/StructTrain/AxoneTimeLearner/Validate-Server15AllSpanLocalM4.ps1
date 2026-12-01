[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
    [ValidatePattern('^work/axone_timelearner/[a-z0-9-]+$')][string]$SourceBranch='work/axone_timelearner/40-five-duration-after-observer'
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01"
$runtime="$data\Runtime\$short-release-01";$setup="$data\Setup\prepare-$short-01";$buildEvidence="$data\Builds\build-$short-01"
$seal="$control\Seal-Server15Attempt-after-observer-v1.py";$initializer="$control\Initialize-Server15-managed-v3.ps1"
if((Get-FileHash -LiteralPath $seal).Hash -ne $SealSha256){throw 'All-span archive adapter changed'}
if((Get-FileHash -LiteralPath $initializer).Hash -ne 'D2F3065BEA185B28DC1A42BF6BBC4B46DD28E18E414DC5A691719CD8069DBD26'){throw 'Initializer changed'}
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$previous="$control\feedback-observer-sequence-01";$deadline=[DateTime]::UtcNow.AddHours(12)
while($true){
    $s=Get-Content -LiteralPath "$previous\state.json" -Raw|ConvertFrom-Json
    $launch=Get-Content -LiteralPath "$previous\launch.json" -Raw|ConvertFrom-Json
    if($s.root_commit -ne 'fb3d668121eb8342a1738aab334d40469a2c33fd' -or
       $launch.root_commit -ne $s.root_commit -or $s.process_id -ne $launch.process_id){throw 'Observer prerequisite identity changed'}
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$($s.process_id)";$alive=$false
    if($p -and $p.CommandLine -match ' -EncodedCommand ([A-Za-z0-9+/=]+)$'){
        $body=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]));$alive=($body -ceq $launch.wrapper)
    }
    if($s.finished -eq $true -and !$alive){
        break
    }
    if(!$alive){throw 'Previous controller handle missing without terminal closure; inspect original attempt'}
    if([DateTime]::UtcNow -gt $deadline){throw 'Previous sequence is still live; no all-span build or model was started'}
    Start-Sleep -Seconds 5
}
$snapshot=Get-Content -LiteralPath "$control\feedback-observer-acceptance-01\result.json" -Raw|ConvertFrom-Json
if($snapshot.kind -ne 'axone_feedback_observer_acceptance_snapshot' -or $snapshot.complete -ne $true -or
   $snapshot.source_root_commit -ne $s.root_commit -or $snapshot.models_executed -ne $false -or
   $snapshot.audited_engineering_windows -ne 52 -or $snapshot.M4_windows_bytewise_equal -ne 9 -or
   $snapshot.native_groups.Count -ne 5 -or $snapshot.analysis_groups.Count -ne 3 -or
   ($s.complete -ne $true -and ($snapshot.recovered_only_archive_kind_registration -ne $true -or
     $snapshot.original_sequence_complete -ne $false -or $snapshot.original_sequence_state_modified -ne $false -or
     $snapshot.analysis_reexecuted -ne $false))){
    throw 'Full observer acceptance readback required; original controller state is preserved'
}
$parent='fb3d6681';$accepted=@{}
foreach($item in @(
    @{id="local-feedback-observer-full-$parent-01-analysis-01";kind='axone_local_training_analysis'},
    @{id="cold-feedback-full-$parent-01-analysis-01";kind='axone_local_m4_initialization_analysis'},
    @{id="local-m4-observer-control-full-$parent-01-analysis-01";kind='axone_local_feedback_m4_control_analysis'})){
    $pointer="$data\Seals\$($item.id)\pointer.archive.json"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
    if($LASTEXITCODE){throw 'Observer prerequisite archive readback failed'}
    $p=Get-Content -LiteralPath $pointer -Raw|ConvertFrom-Json
    $a=Get-Content -LiteralPath "$data\Experiments\$($item.id)\result.json" -Raw|ConvertFrom-Json
    if($p.status.role -ne 'analysis' -or $p.status.analysis_complete -ne $true -or
       $p.attempt_relative -ne "Experiments/$($item.id)" -or $a.analysis_complete -ne $true -or $a.kind -ne $item.kind){
        throw 'Accepted observer analysis required before all-span execution'
    }
    $accepted[$item.kind]=$a
}
$engineering=$accepted['axone_local_training_analysis'];$cold=$accepted['axone_local_m4_initialization_analysis']
$controlAnalysis=$accepted['axone_local_feedback_m4_control_analysis']
if($engineering.source_commit -ne $s.root_commit -or $engineering.native_group_cases -ne 61 -or
   $engineering.rows.Count -ne 9 -or ($engineering.rows|Measure-Object complete_windows -Sum).Sum -ne 52 -or
   $engineering.observer_pairs.Count -ne 2 -or
   @($engineering.observer_pairs|Where-Object {$_.primary_bytewise_equal -ne $true -or $_.numerical_journals_equal -ne $true}).Count -ne 0 -or
   $cold.source_closure.root.head -ne $s.root_commit -or $cold.native_cases -ne 11 -or
   $controlAnalysis.source_commit -ne $s.root_commit -or $controlAnalysis.windows -ne 9 -or
   $controlAnalysis.trace_pairs.Count -ne 9 -or
   @($controlAnalysis.trace_pairs|Where-Object {$_.trace.bytewise_equal -ne $true -or $_.feedback_trace.bytewise_equal -ne $true}).Count -ne 0){
    throw 'Complete observer equivalence, cold construction and M4 regression proofs required'
}
$lock=$null
try {
    $lock=[IO.File]::Open("$control\all-span-local-worker.lock",[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe'" |
        Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
    if($active){throw 'An axon build or native process is active'}
    foreach($path in @($sdk,$build,$runtime,$setup,$buildEvidence)){if(Test-Path -LiteralPath $path){throw 'Fresh SDK/build namespaces required'}}
    if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB free before building'}
    try {
        & $initializer -RootCommit $RootCommit -CloneRoot $sdk -EvidenceRoot $setup -ExpectedVolumeSerial 'CC129017' `
            -RootBranch $SourceBranch -ModuleWorkBranch $SourceBranch
        if($LASTEXITCODE){throw 'All-span SDK initialization failed'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$setup\controller-producer.ps1"
        & "$sdk\Scripts\StructTrain\AxoneTimeLearner\Build-Server15.ps1" -Action all `
            -VcpkgRoot 'C:\Projects\vcpkg-5cad' -QtRoot 'C:\Qt\5.15.2\msvc2019_64' `
            -CMakeExecutable 'C:\Qt\Tools\CMake_64\bin\cmake.exe' -NinjaExecutable 'C:\Qt\Tools\Ninja\ninja.exe' `
            -BuildRoot $build -RuntimeRoot $runtime -DependencyRoot 'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests' `
            -EvidenceRoot $buildEvidence -PythonExecutable $python -Jobs 6 `
            -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj',
                'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_CompositeTraining.cpp.obj')
        if($LASTEXITCODE){throw 'All-span build failed'}
    } finally {
        foreach($x in @(@{path=$setup;id="prepare-$short-01";role='setup';terminal='initialization.json'},
            @{path=$buildEvidence;id="build-$short-01";role='build';terminal='build-result.json'})){
            if(Test-Path -LiteralPath "$($x.path)\$($x.terminal)"){
                & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $x.path --role $x.role --seal-id $x.id
                if($LASTEXITCODE){throw 'Setup/build sealing failed'}
                & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$($x.id)\pointer.archive.json"
                if($LASTEXITCODE){throw 'Setup/build archive readback failed'}
            }
        }
    }
    $scripts="$sdk\Scripts\StructTrain\AxoneTimeLearner";$protocols="$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols"
    function Invoke-Batch([string]$Id,[string]$Protocol,[string]$ColdCase='') {
        $arguments=@('-I','-S','-B',"$scripts\run_all_span_local_gate.py",'--source-root',$sdk,'--runtime',$runtime,
            '--cache',"$build\CMakeCache.txt",'--data-root',$data,'--protocol',"$protocols\$Protocol",
            '--root-commit',$RootCommit,'--attempt-id',$Id)
        if($ColdCase){$arguments+=@('--cold-case-id',$ColdCase)}
        & $python @arguments
        if($LASTEXITCODE){throw "All-span native batch stopped, without retry: $Id"}
    }
    function Invoke-Audit([string]$Id,[bool]$Training,[string]$ColdPointer='') {
        $analysisId="$Id-analysis-01";$output="$data\Experiments\$analysisId";$helper="$scripts\Analyze-Server15NativeProbeCost.py"
        $script=if($Training){'Analyze-Server15LocalM4Study.py'}else{'Analyze-Server15ColdFeedback.py'}
        $arguments=@('-I','-S','-B',"$scripts\$script",'--data-root',$data,'--archive-id',$archive,
            '--gate-pointer',"$data\Seals\$Id\pointer.archive.json",'--archive-adapter',$seal,'--archive-adapter-sha256',$SealSha256,
            '--gate-helper',$helper,'--gate-helper-sha256',(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant(),
            '--output',$output,'--all-spans')
        if($Training){$arguments+=@('--canonical-pointer',"$data\Seals\canonical-pilot-full-379222ec-01\pointer.archive.json",'--cold-pointer',$ColdPointer)}
        & $python @arguments
        $analysisExit=$LASTEXITCODE
        if(!(Test-Path -LiteralPath "$output\result.json")){throw 'All-span analysis has no terminal record'}
        Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
        & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $analysisId
        if($LASTEXITCODE){throw 'All-span analysis sealing failed'}
        & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
        if($LASTEXITCODE -or $analysisExit){throw 'All-span independent audit failed; original native data preserved'}
    }
    Invoke-Batch "p5-all-spans-cold-smoke-$short-01" 'P5-all-spans-local-m4-initialization-v1.json' `
        'P5AllSpansLocalM4/AxoneLocalM4Study.ConstructsCompleteColdGraphWithoutCalculation/span480_hetero_teacher_plastic'
    $cold="p5-all-spans-cold-full-$short-01"
    Invoke-Batch $cold 'P5-all-spans-local-m4-initialization-v1.json'
    Invoke-Audit $cold $false
    $coldPointer="$data\Seals\$cold-analysis-01\pointer.archive.json";$analysisPointers=@()
    foreach($span in @(25,50,100,200,480)){
        $id="p5-local-span$span-full-$short-01"
        Invoke-Batch $id "P5-all-spans-local-m4-training-span$span-v1.json"
        Invoke-Audit $id $true $coldPointer
        $analysisPointers+="$data\Seals\$id-analysis-01\pointer.archive.json"
    }
    $summaryId="p5-all-spans-training-$short-01-summary-01";$output="$data\Experiments\$summaryId"
    $arguments=@('-I','-S','-B',"$scripts\Analyze-Server15AllSpanLocalM4.py",'--data-root',$data,'--archive-id',$archive,
        '--archive-adapter',$seal,'--archive-adapter-sha256',$SealSha256,'--cold-pointer',$coldPointer,'--output',$output,
        '--training-pointers')+$analysisPointers
    & $python @arguments
    $summaryExit=$LASTEXITCODE
    if(!(Test-Path -LiteralPath "$output\result.json")){throw 'All-span summary has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $summaryId
    if($LASTEXITCODE){throw 'All-span summary sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$summaryId\pointer.archive.json"
    if($LASTEXITCODE -or $summaryExit){throw 'All-span joined audit failed; no model was replayed'}
} finally {
    if($lock){$lock.Dispose()}
}
