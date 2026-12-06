param([ValidateSet('Peer','Consolidate')][string]$Mode)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ctl='C:\Projects\nmsdk-axone-control'
function Read-Receipt([string]$path){
    $raw=[IO.File]::ReadAllBytes($path)
    $value=[Text.Encoding]::UTF8.GetString($raw).TrimStart([char]0xFEFF)|ConvertFrom-Json
    [pscustomobject]@{raw=$raw;value=$value}
}
function Natural($job){
    $job.execution -eq 'completed' -and $job.validity -eq 'valid' -and $job.returncode -eq 0 -and
        $job.all_processes_closed -and -not $job.descendants_terminated
}
function File-Record([string]$path){
    [ordered]@{bytes=(Get-Item -LiteralPath $path).Length;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
function Copy-Receipt([string]$source,[string]$name){
    $file=Get-Item -LiteralPath $source
    if($file.Length -gt 1MB){throw 'compact_receipt_budget'}
    $raw=[IO.File]::ReadAllBytes($source);$target=Join-Path $output $name
    [IO.File]::WriteAllBytes($target,$raw)
    [ordered]@{name=$name;source=$source;record=(File-Record $target)}
}
if($Mode -eq 'Peer'){
    if($env:COMPUTERNAME -ne 'MINIPC'){throw 'peer8_only'}
    $output=Join-Path $ctl 'peer-compiler264-peer-readback-02'
    $owner=(Read-Receipt (Join-Path $ctl 'peer-compiler264-owner-02\result.json')).value
    if(-not $owner.finished){throw 'peer_not_finished'}
    if(Test-Path -LiteralPath $output){throw 'fresh_peer_snapshot_required'}
    New-Item -ItemType Directory -Path $output|Out-Null
    $inputs=@(
        @('peer-compiler264-source-02\source.json','peer-compiler264-peer-source-manifest-02.json'),
        @('peer-compiler264-owner-02\result.json','peer-compiler264-peer-owner-02.json'),
        @('peer-compiler264-syntax-02\syntax.json','peer-compiler264-peer-syntax-02.json'),
        @('peer-compiler264-syntax-02\result.json','peer-compiler264-peer-owned-job-02.json'),
        @('peer-compiler264-syntax-02\limits-before-exec.json','peer-compiler264-peer-limits-02.json'),
        @('peer-compiler264-syntax-02\owned-process.json','peer-compiler264-peer-owned-process-02.json'),
        @('peer-compiler264-syntax-02\request.json','peer-compiler264-peer-request-02.json'),
        @('peer-compiler264-syntax-02\compiler.stdout.log','peer-compiler264-peer-stdout-02.log'),
        @('peer-compiler264-syntax-02\compiler.stderr.log','peer-compiler264-peer-stderr-02.log')
    )
    $records=@(foreach($row in $inputs){$path=Join-Path $ctl $row[0];if(Test-Path -LiteralPath $path){Copy-Receipt $path $row[1]}})
}else{
    if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
    $peerInput=Join-Path $ctl 'peer-compiler264-peer-readback-02'
    $transport=(Read-Receipt (Join-Path $peerInput 'transport-files.json')).value
    foreach($row in $transport){$record=File-Record (Join-Path $peerInput $row.name);if($record.bytes -ne $row.bytes -or $record.sha256 -ne $row.sha256){throw 'peer_transport_mismatch'}}
    $owner=(Read-Receipt (Join-Path $peerInput 'peer-compiler264-peer-owner-02.json')).value
    $package=(Read-Receipt (Join-Path $ctl 'peer-compiler264-package-owner-01\result.json')).value
    if(-not $owner.finished -or -not $package.finished){throw 'owners_not_finished'}
    $output=Join-Path $ctl 'peer-compiler264-consolidated-readback-02'
    if(Test-Path -LiteralPath $output){throw 'fresh_consolidation_required'}
    New-Item -ItemType Directory -Path $output|Out-Null
    $records=@(foreach($row in $transport){Copy-Receipt (Join-Path $peerInput $row.name) $row.name})
    $data='E:\Nmsdk-AxoneTimeLearner-Data'
    $share='E:\Nmsdk-AxoneTimeLearner-Exchange\Toolkits\peer-compiler264-01'
    $inputs=@(
        @((Join-Path $ctl 'peer-compiler264-package-source-01\source.json'),'peer-compiler264-package-source-manifest-01.json'),
        @((Join-Path $ctl 'peer-compiler264-package-owner-01\result.json'),'peer-compiler264-package-owner-01.json'),
        @((Join-Path $data 'Reviews\peer-compiler264-package-01\verification.json'),'peer-compiler264-package-verification-01.json'),
        @((Join-Path $data 'Reviews\peer-compiler264-package-01\result.json'),'peer-compiler264-package-owned-job-01.json'),
        @((Join-Path $share 'package.json'),'peer-compiler264-package-pointer-01.json')
    )
    $records+=@(foreach($row in $inputs){Copy-Receipt $row[0] $row[1]})
    $syntax=(Read-Receipt (Join-Path $peerInput 'peer-compiler264-peer-syntax-02.json')).value
    $manifest=(Read-Receipt (Join-Path $share 'manifest.json')).value
    $accepted=$owner.complete -and (Natural $owner.owned_job) -and $syntax.complete -and $syntax.returncode -eq 0 -and
        $syntax.syntax_translation_units_checked -eq 1 -and $package.complete -and (Natural $package.owned_job)
    $summary=[ordered]@{kind='axone_peer_portable_compiler_consolidated_readback';complete=$accepted;
        observed_utc=[DateTime]::UtcNow.ToString('o');models_executed=$false;full_build_admitted=$false;
        native175_admitted=$false;existing_dendritic_files_changed=$false;global_toolsets_changed=$false;
        compiler_source_check_accepted=$accepted;source_root=$manifest.protocol.accepted_CPP_root;
        pulse_commit=$manifest.protocol.accepted_pulse_commit;producer_commit=$package.package.producer_commit;
        package_files=$package.package.files;package_bytes=$package.package.total_bytes;records=$records}
    [IO.File]::WriteAllText((Join-Path $output 'peer-compiler264-consolidation-02.json'),($summary|ConvertTo-Json -Depth 10)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
}
$files=@(Get-ChildItem -LiteralPath $output -File|ForEach-Object {$r=File-Record $_.FullName;[ordered]@{name=$_.Name;bytes=$r.bytes;sha256=$r.sha256}})
$path=Join-Path $output 'transport-files.json'
[IO.File]::WriteAllText($path,($files|ConvertTo-Json -Depth 4)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{mode=$Mode;files=$files.Count;manifest=(File-Record $path)}|ConvertTo-Json -Depth 4 -Compress
