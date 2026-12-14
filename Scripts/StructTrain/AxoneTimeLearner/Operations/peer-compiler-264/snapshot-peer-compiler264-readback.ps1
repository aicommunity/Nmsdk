param([ValidateSet('Peer','Consolidate')][string]$Mode)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ctl='C:\Projects\nmsdk-axone-control'
function Read-Receipt([string]$path){
    for($attempt=0;$attempt -lt 20;$attempt++){
        $stream=[IO.File]::Open($path,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$memory=New-Object IO.MemoryStream
        try{$stream.CopyTo($memory);$raw=$memory.ToArray()}finally{$stream.Dispose();$memory.Dispose()}
        try{$value=[Text.Encoding]::UTF8.GetString($raw).TrimStart([char]0xFEFF)|ConvertFrom-Json;break}catch{if($attempt -eq 19){throw};Start-Sleep -Milliseconds 100}
    }
    [pscustomobject]@{raw=$raw;value=$value}
}
function Record([string]$path){[ordered]@{bytes=(Get-Item -LiteralPath $path).Length;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}}
function Copy-Receipt([string]$path,[string]$name){
    $r=Read-Receipt $path;if($r.raw.Length -gt 1MB){throw 'compact_receipt_budget'}
    [IO.File]::WriteAllBytes((Join-Path $output $name),$r.raw)
}
function Accepted($owner){
    $owner.finished -and $owner.complete -and $owner.owned_job.execution -eq 'completed' -and
        $owner.owned_job.validity -eq 'valid' -and $owner.owned_job.returncode -eq 0 -and
        $owner.owned_job.all_processes_closed -and -not $owner.owned_job.descendants_terminated -and
        $owner.verification.complete -and $owner.verification.files_verified -eq 20300 -and
        $owner.verification.compiler_returncode -eq 0 -and -not $owner.original_outer_job_accepted
}
if($Mode -eq 'Peer'){
    if($env:COMPUTERNAME -ne 'MINIPC'){throw 'peer8_only'}
    $owner=(Read-Receipt (Join-Path $ctl 'peer-compiler264-completed-readback-01\result.json')).value
    if(-not (Accepted $owner)){throw 'finite_readback_not_accepted'}
    $output=Join-Path $ctl 'peer-compiler264-finite-receipts-01'
    if(Test-Path -LiteralPath $output){throw 'fresh_peer_finite_receipts_required'}
    New-Item -ItemType Directory -Path $output|Out-Null
    $inputs=@(
        @('peer-compiler264-readback-source-01\source.json','peer-compiler264-readback-source-manifest-01.json'),
        @('peer-compiler264-completed-readback-01\result.json','peer-compiler264-completed-readback-owner-01.json'),
        @('peer-compiler264-readback-checks-01\verification.json','peer-compiler264-completed-readback-checks-01.json'),
        @('peer-compiler264-readback-checks-01\result.json','peer-compiler264-completed-readback-owned-job-01.json'),
        @('peer-compiler264-readback-checks-01\limits-before-exec.json','peer-compiler264-completed-readback-limits-01.json'),
        @('peer-compiler264-readback-checks-01\owned-process.json','peer-compiler264-completed-readback-owned-process-01.json'),
        @('peer-compiler264-readback-checks-01\request.json','peer-compiler264-completed-readback-request-01.json')
    )
    foreach($row in $inputs){Copy-Receipt (Join-Path $ctl $row[0]) $row[1]}
}else{
    if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
    $peerInput=Join-Path $ctl 'peer-compiler264-finite-receipts-01'
    $rows=(Read-Receipt (Join-Path $peerInput 'transport-files.json')).value
    foreach($row in $rows){$actual=Record (Join-Path $peerInput $row.name);if($actual.bytes -ne $row.bytes -or $actual.sha256 -ne $row.sha256){throw 'finite_receipt_transport_mismatch'}}
    $owner=(Read-Receipt (Join-Path $peerInput 'peer-compiler264-completed-readback-owner-01.json')).value
    if(-not (Accepted $owner)){throw 'finite_readback_not_accepted'}
    $output=Join-Path $ctl 'peer-compiler264-finite-consolidated-01'
    if(Test-Path -LiteralPath $output){throw 'fresh_finite_consolidation_required'}
    New-Item -ItemType Directory -Path $output|Out-Null
    foreach($row in $rows){Copy-Receipt (Join-Path $peerInput $row.name) $row.name}
    $inputs=@(
        @('peer-main-queue250-authority-n15-01\result.json','peer-compiler264-parallel-main-queue-01.json'),
        @('cohort-foundations260-native-owner-01\result.json','peer-compiler264-parallel-native153-01.json'),
        @('private-peer-sdk261-build-owner-02\result.json','peer-compiler264-parallel-build175-01.json')
    )
    foreach($row in $inputs){Copy-Receipt (Join-Path $ctl $row[0]) $row[1]}
    $os=Get-CimInstance Win32_OperatingSystem
    $summary=[ordered]@{kind='axone_peer_portable_compiler_source_admission';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
        compiler_source_check_accepted=$true;verified_files=20300;compiler_replayed=$false;models_executed=$false;
        full_build_admitted=$false;native175_admitted=$false;original_outer_job_accepted=$false;
        unknown_descendant_role_inferred=$false;server15_available_physical_bytes=([uint64]$os.FreePhysicalMemory*1024);
        source_root=$owner.verification.source_root;pulse_commit=$owner.verification.pulse_commit;
        finite_reader_producer_commit=$owner.verification.source_producer_commit}
    [IO.File]::WriteAllText((Join-Path $output 'peer-compiler264-source-admission-01.json'),($summary|ConvertTo-Json -Depth 6)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
}
$files=@(Get-ChildItem -LiteralPath $output -File|ForEach-Object {$r=Record $_.FullName;[ordered]@{name=$_.Name;bytes=$r.bytes;sha256=$r.sha256}})
$path=Join-Path $output 'transport-files.json';[IO.File]::WriteAllText($path,($files|ConvertTo-Json -Depth 4)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{mode=$Mode;files=$files.Count;manifest=(Record $path)}|ConvertTo-Json -Depth 4 -Compress
