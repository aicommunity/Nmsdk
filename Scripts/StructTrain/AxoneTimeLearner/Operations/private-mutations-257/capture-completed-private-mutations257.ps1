Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control'
$qualification=Join-Path $ctl 'private-mutations257-source-qualification-01'
$result=Get-Content -LiteralPath (Join-Path $qualification 'result.json') -Raw|ConvertFrom-Json
if(-not $result.finished -or -not $result.complete){throw 'source_qualification_not_accepted'}
if($result.root_commit -ne 'e76c96a9556932c340db3d255888ffff275d2d70' -or
   $result.pulse_commit -ne '9f7f48821f03d53dd802c635114dde97f941e748' -or
   $result.bin_commit -ne '199bd1593973cd9c8f64aa462be471bcaa80d5dd' -or
   $result.actual_translation_units_syntax_checked -ne 4){throw 'unexpected_source_qualification'}
$job=$result.syntax_owned_job
if($job.execution -ne 'completed' -or $job.validity -ne 'valid' -or
   $job.returncode -ne 0 -or -not $job.all_processes_closed -or $job.descendants_terminated){throw 'syntax_job_not_naturally_closed'}
$output=Join-Path $ctl 'private-mutations257-accepted-readback-01'
if(Test-Path -LiteralPath $output){throw 'fresh_readback_output_required'}
New-Item -ItemType Directory -Path $output | Out-Null
$inputs=@(
    @((Join-Path $qualification 'result.json'),'private-mutations257-source-acceptance-01.json'),
    @((Join-Path $qualification 'source-files.json'),'private-mutations257-source-files-01.json'),
    @((Join-Path $ctl 'private-mutations257-source-01\source.json'),'private-mutations257-source-manifest-01.json'),
    @('E:\Nmsdk-AxoneTimeLearner-Data\Reviews\private-mutations257-syntax-01\syntax.json','private-mutations257-syntax-checks-01.json'),
    @('E:\Nmsdk-AxoneTimeLearner-Data\Reviews\private-mutations257-syntax-01\result.json','private-mutations257-owned-job-01.json'),
    @((Join-Path $ctl 'peer-main-queue236-exports\20261206T061735237592-175ce0ef\result.json'),'queue-pipeline250-bin-export-02.json'),
    @((Join-Path $ctl 'peer-main-queue250-authority-n15-01\result.json'),'queue-pipeline250-followup-02.json'),
    @((Join-Path $ctl 'combined-sdk255-build-owner-01\result.json'),'p7-sdk255-build-progress-02.json'),
    @((Join-Path $ctl 'combined-sdk255-build-owner-01\build-controller\result.json'),'p7-sdk255-controller-progress-02.json')
)
$records=@(foreach($row in $inputs){
    $raw=[IO.File]::ReadAllBytes($row[0]);$text=[Text.Encoding]::UTF8.GetString($raw)
    $null=$text|ConvertFrom-Json
    if($raw.Length -gt 1MB){throw 'receipt_file_budget'}
    $destination=Join-Path $output $row[1]
    [IO.File]::WriteAllBytes($destination,$raw)
    [ordered]@{name=$row[1];source_path=$row[0];bytes=$raw.Length;sha256=(Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()}
})
$state=[ordered]@{kind='axone_private_mutations257_finite_accepted_readback';schema_version=1;complete=$true;
    observed_utc=[DateTime]::UtcNow.ToString('o');models_executed=$false;tests_or_compilers_repeated=$false;
    original_jobs_or_limits_changed=$false;source_qualification_accepted=$true;source_files_verified=$result.source_files_verified;
    actual_translation_units_syntax_checked=4;new_physical_tests_executed=0;full_163_native_suite_accepted=$false;
    mutable_queue_and_build_documents_are_snapshots_only=$true;records=$records}
[IO.File]::WriteAllText((Join-Path $output 'result.json'),($state|ConvertTo-Json -Depth 7)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$state|Select-Object kind,complete,observed_utc,source_files_verified,actual_translation_units_syntax_checked,new_physical_tests_executed|ConvertTo-Json -Compress
