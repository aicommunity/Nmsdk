param(
    [Parameter(Mandatory=$true)][ValidateSet('aggregate','postflight')][string]$Phase,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$DriverCommit,
    [switch]$ValidateOnly
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$canonical=Join-Path $control 'p7-complete-control466-source-01'
$cache='C:\Projects\nmsdk-axone-timelearner'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$workspace='Scripts/StructTrain/AxoneTimeLearner/Operations/p7-complete466/Register-CompleteP7Phase466.ps1'
$producerRoot='fdb47a02526909f762c4a86fcbc6b5cda14856cb'
$producerBin='75516c83b27e5a7375096152a1901d78f1d4a270'
$family='p7wc-4683d09e-42780600b185'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$env:GIT_NO_LAZY_FETCH='1'
$env:GIT_OPTIONAL_LOCKS='0'

function File-Reference([string]$Path){
    $item=Get-Item -LiteralPath $Path
    if($item.PSIsContainer -or $item.Length -gt 1MB){throw 'bounded_regular_metadata'}
    @{path=$item.FullName;bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()}
}
function Read-Small([string]$Path){$null=File-Reference $Path;[IO.File]::ReadAllText($Path)|ConvertFrom-Json}
function Same-Reference($Actual,$Expected){
    $Actual.path -ceq $Expected.path -and $Actual.bytes -eq $Expected.bytes -and $Actual.sha256 -ceq $Expected.sha256
}

# The administration driver has its own Git origin, separate from the
# immutable Python execution producer. Do not edit canonical/source.json.
$self=File-Reference $PSCommandPath
$size=& $git -C $cache cat-file -s ($DriverCommit+':'+$workspace)
if($LASTEXITCODE -or [long]$size -ne $self.bytes){throw 'driver_git_size'}
$start=[Diagnostics.ProcessStartInfo]::new()
$start.FileName=$git;$start.Arguments='-C "'+$cache+'" show '+$DriverCommit+':'+$workspace
$start.UseShellExecute=$false;$start.CreateNoWindow=$true
$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
$process=[Diagnostics.Process]::Start($start);$errorText=$process.StandardError.ReadToEndAsync()
$hasher=[Security.Cryptography.SHA256]::Create()
try{$digest=([BitConverter]::ToString($hasher.ComputeHash($process.StandardOutput.BaseStream))).Replace('-','').ToLowerInvariant()}
finally{$hasher.Dispose()}
$process.WaitForExit()
if($process.ExitCode -or $digest -cne $self.sha256){throw ('driver_git_bytes '+$errorText.Result)}

$sourcePath=Join-Path $canonical 'source.json';$source=Read-Small $sourcePath
if($source.kind -cne 'axone_P7_host_operational_source' -or $source.root_commit -cne $producerRoot -or $source.bin_commit -cne $producerBin){throw 'canonical466_source'}
foreach($row in $source.files){
    $ref=File-Reference (Join-Path $canonical $row.name)
    if($ref.bytes -ne $row.bytes -or $ref.sha256 -cne $row.sha256){throw 'canonical_source_changed'}
}
$previous=if($Phase -eq 'aggregate'){'control'}else{'aggregate'}
$entries=@{preflight='prepare-p7-complete466.py';control='run-p7-complete466.py';aggregate='aggregate-p7-complete466.py';postflight='read-p7-complete466.py'}
$limits=@{control=@(27917287424L,64,391000);aggregate=@(4294967296L,32,5400)}
$ownerPath=Join-Path $control ('p7-complete-control466-'+$previous+'-owner-01\result.json')
$proofPath=Join-Path $data ('Reviews\p7-complete-control466-'+$previous+'-01\verification.json')
$job=Join-Path $control ('p7-complete-control466-'+$previous+'-job-01')
$owner=Read-Small $ownerPath;$proof=Read-Small $proofPath
$identity=Read-Small (Join-Path $job 'owned-process.json');$request=Read-Small (Join-Path $job 'request.json')
$closed=$owner.owned_job
if(!$owner.complete -or !$owner.finished -or $owner.phase -cne $previous -or !$proof.complete -or !$proof.finished -or $proof.phase -cne $previous -or $closed.execution -cne 'completed' -or $closed.validity -cne 'valid' -or $closed.returncode -ne 0 -or !$closed.all_processes_closed -or $closed.descendants_terminated){throw 'closed_previous_phase_required'}
if(!(Same-Reference (File-Reference $proofPath) $owner.verification) -or $identity.job_name -cne $closed.job_name -or $identity.job_name -cne $request.job_name -or $identity.creation_filetime -cne $closed.process_times.creation_filetime -or !([long]$closed.process_times.exit_filetime -gt [long]$identity.creation_filetime)){throw 'previous_original_process_binding'}
$priorEntry=File-Reference (Join-Path $control $entries[$previous])
if($request.entry.path -cne $priorEntry.path -or $request.entry.size -ne $priorEntry.bytes -or $request.entry.sha256 -cne $priorEntry.sha256 -or $request.working_directory -cne $job -or @($request.arguments).Count -ne 1 -or $request.arguments[0] -cne '--worker' -or $request.memory_bytes -ne $limits[$previous][0] -or $request.maximum_processes -ne $limits[$previous][1] -or $request.maximum_wall_seconds -ne $limits[$previous][2]){throw 'previous_entry_and_limits'}
if($proof.source_binding.root_commit -cne $producerRoot -or $proof.source_binding.bin_commit -cne $producerBin -or $proof.plan.control_family -cne $family -or $proof.plan.control_counts.serial -ne 1 -or $proof.plan.control_counts.parallel -ne 10 -or !(Same-Reference (File-Reference $sourcePath) $proof.source_binding.source_descriptor)){throw 'same_closed466_family_source'}

$entry=$entries[$Phase];$target=Join-Path $control ('p7-complete-control466-registration-'+$Phase+'-01')
$task='AX466-P7-Complete-Corpus-'+$Phase+'-n15-01'
if((Test-Path -LiteralPath $target) -or (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue)){throw 'fresh_registration_required_no_retry'}
$row=@($source.files|Where-Object name -CEQ $entry)
if($row.Count -ne 1){throw 'phase_entry_record'}
$entryRef=File-Reference (Join-Path $control $entry)
if($entryRef.bytes -ne $row[0].bytes -or $entryRef.sha256 -cne $row[0].sha256){throw 'actual_phase_entry'}
$binding=@{phase=$Phase;task=$task;driver_commit=$DriverCommit;driver=$self;canonical_source=(File-Reference $sourcePath);previous_owner=(File-Reference $ownerPath);previous_proof=(File-Reference $proofPath);entry=$entryRef;models_executed_by_registrar=$false;scientific_P7_admitted=$false}
if($ValidateOnly){$binding|ConvertTo-Json -Depth 5 -Compress;exit 0}

New-Item -ItemType Directory -Path $target|Out-Null
[IO.File]::Copy((Join-Path $canonical $entry),(Join-Path $target $entry),$false)
$registration=@{kind='axone_P7_host_operational_registration_source';schema_version=1;root_commit=$producerRoot;bin_commit=$producerBin;files=@($row[0]);entry_record=$entryRef;canonical_source=$binding.canonical_source;registration_binding=$binding}
[IO.File]::WriteAllText((Join-Path $target 'source.json'),($registration|ConvertTo-Json -Depth 7)+[char]10,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $target 'registration-binding.json'),($binding|ConvertTo-Json -Depth 5)+[char]10,[Text.UTF8Encoding]::new($false))
& (Join-Path $canonical 'Register-AxoneOwnedPipeline.ps1') -SourceDirectory $target -Entry $entry -TaskName $task
if($LASTEXITCODE){throw 'phase_registration_failed_do_not_repeat'}
