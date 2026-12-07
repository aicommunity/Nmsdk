$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output=Join-Path $ctl 'closed-queue299-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $output|Out-Null
function ReadSmall([string]$p){if((Get-Item -LiteralPath $p).Length -gt 1048576){throw 'oversize'};return ([IO.File]::ReadAllText($p)|ConvertFrom-Json)}
$runtime=ReadSmall (Join-Path $ctl 'closed-queue299-runtime-owner-02\result.json')
$current=ReadSmall (Join-Path $ctl 'peer-main-queue299-authority-n15-02\result.json')
if($runtime.finished -or $current.finished -or $null -ne $current.error){throw 'expected_live_recovery'}
$live=@(Get-CimInstance Win32_Process -Filter 'ProcessId=5868 OR ProcessId=10588 OR ProcessId=16464'|Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine)
$process=@($live|Where-Object {$_.ProcessId -eq $runtime.owned_process.pid})
if($process.Count -ne 1 -or $process[0].CreationDate.ToUniversalTime().ToFileTimeUtc() -ne [long]$runtime.owned_process.creation_filetime){throw 'exact_authority_identity'}
$observation=[ordered]@{kind='axone_closed_queue299_live_observation';utc=[DateTime]::UtcNow.ToString('o');runtime_finished=$runtime.finished;queue_finished=$current.finished;producer=$current.authority_implementation_commit;groups=@($current.groups|Select-Object group_ordinal,phase,execution_node);reader_jobs=$current.reader_jobs;live_processes=$live;new_authority_identity_verified=$true;completion_claimed=$false}
[IO.File]::WriteAllText((Join-Path $output 'live-observation.json'),(($observation|ConvertTo-Json -Depth 5)+[char]10),[Text.UTF8Encoding]::new($false))
$paths=[ordered]@{
 'terminal272.json'=(Join-Path $ctl 'peer-main-queue272-authority-n15-01\result.json')
 'terminal272-unpublished.tmp'=(Join-Path $ctl 'peer-main-queue272-authority-n15-01\result.json.50f559f999004199b589771f7b167693.tmp')
 'first-runtime-owner.json'=(Join-Path $ctl 'closed-queue299-runtime-owner-01\result.json')
 'live-runtime-owner.json'=(Join-Path $ctl 'closed-queue299-runtime-owner-02\result.json')
 'source-tests.log'=(Join-Path $data 'Reviews\closed-queue299-source-01\source-tests.log')
 'runtime-request.json'=(Join-Path $data 'Reviews\closed-queue299-authority-job-02\request.json')
 'runtime-process.json'=(Join-Path $data 'Reviews\closed-queue299-authority-job-02\owned-process.json')
 'runtime-limits-before.json'=(Join-Path $data 'Reviews\closed-queue299-authority-job-02\limits-before-exec.json')
 'live-observation.json'=(Join-Path $output 'live-observation.json')
 'export-closed-queue299.ps1'=$PSCommandPath
}
foreach($n in @('01','02')){
 $paths[$n+'-source.json']=Join-Path $ctl ('closed-queue299-source-'+$n+'\source.json')
 $paths[$n+'-owner.json']=Join-Path $ctl ('closed-queue299-source-owner-'+$n+'\result.json')
 $paths[$n+'-verification.json']=Join-Path $data ('Reviews\closed-queue299-source-'+$n+'\verification.json')
 $paths[$n+'-protocol.json']=Join-Path $ctl ('closed-queue299-source-'+$n+'\protocol.json')
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$n+'-'+$pair[0]]=Join-Path $data ('Reviews\closed-queue299-source-job-'+$n+'\'+$pair[1])
  $paths[$n+'-cli-'+$pair[0]]=Join-Path $data ('Reviews\closed-queue299-source-'+$n+'\unqualified-cli-job\'+$pair[1])
 }
}
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 1048576){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 1048576){throw 'total_budget'}
 $target=Join-Path $output $name
 if($target -ne $path){[IO.File]::WriteAllBytes($target,$raw)}
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$v=[ordered]@{kind='axone_closed_queue299_technical_receipt';files=$rows;total_bytes=$total;models_repeated=$false;tests_repeated=$false;live_authority_completed=$false;scientific_matrix_completed=$false}
$path=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($path,(($v|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
