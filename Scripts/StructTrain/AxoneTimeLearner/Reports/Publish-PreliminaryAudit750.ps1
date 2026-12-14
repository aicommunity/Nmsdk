param([Parameter(Mandatory=$true)][string]$InputDirectory)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$expected='C:\Projects\nmsdk-axone-control\p8-audit750-publication-01'
if ([IO.Path]::GetFullPath($InputDirectory).TrimEnd('\') -ne $expected) { throw 'unexpected_input' }
$destination='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-preliminary-audit750-publication-01'
if (Test-Path -LiteralPath $destination) { throw 'fresh_output_required' }
$manifestPath=Join-Path $InputDirectory 'input-manifest.json'
if ((Get-Item -LiteralPath $manifestPath).Length -gt 32768) { throw 'manifest_bound' }
$inputRecord=[IO.File]::ReadAllText($manifestPath) | ConvertFrom-Json
if ($inputRecord.kind -ne 'axone_documentary_preliminary_audit_750' -or $inputRecord.files.Count -ne 7) { throw 'input_kind_or_count' }
$total=0L
foreach($row in $inputRecord.files) {
    if ($row.name -notmatch '^[A-Za-z0-9_.-]+$') { throw 'unsafe_name' }
    $path=Join-Path $InputDirectory $row.name
    $item=Get-Item -LiteralPath $path
    $total+=$item.Length
    if($item.Length -gt 1048576 -or $item.Length -ne $row.bytes -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256){throw 'input_bytes'}
}
if($total -gt 4194304){throw 'aggregate_bound'}
New-Item -ItemType Directory -Path $destination | Out-Null
$sources=Join-Path $destination 'Sources'
New-Item -ItemType Directory -Path $sources | Out-Null
foreach($row in $inputRecord.files){Copy-Item -LiteralPath (Join-Path $InputDirectory $row.name) -Destination (Join-Path $sources $row.name)}
Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $sources 'input-manifest.json')
Copy-Item -LiteralPath (Join-Path $InputDirectory 'PreliminaryAudit-20261212.ru.md') -Destination (Join-Path $destination 'Audit.ru.md')
$provenance=[ordered]@{
    kind='axone_documentary_preliminary_audit_750'; generated_at=(Get-Date -Format o)
    host=$env:COMPUTERNAME; source_root_commit=$inputRecord.source_root_commit
    source_bin_commit=$inputRecord.source_bin_commit; source_text_authored_locally=$true
    publication_formed_on_server15=$true; primary_traces_reprocessed=$false
    models_executed=$false; builds_executed=$false; new_scientific_claims=$false
    full_audit_complete=$false; original_goal_status='paused'
    scope='Documentary audit of accepted evidence; current experiments remain unfinished'
}
$utf8=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText((Join-Path $destination 'provenance.json'),($provenance | ConvertTo-Json -Depth 4),$utf8)
$files=@(Get-ChildItem -LiteralPath $destination -File -Recurse | Sort-Object FullName | ForEach-Object {
    [ordered]@{name=$_.FullName.Substring($destination.Length+1).Replace('\','/'); bytes=$_.Length; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
})
if($files.Count -ne 10){throw 'output_count'}
[IO.File]::WriteAllText((Join-Path $destination 'manifest.json'),(@{kind='axone_audit_publication'; files=$files} | ConvertTo-Json -Depth 5),$utf8)
[ordered]@{complete=$true; directory=$destination; files=$files.Count; manifest_sha256=(Get-FileHash -LiteralPath (Join-Path $destination 'manifest.json') -Algorithm SHA256).Hash.ToLowerInvariant(); models_executed=$false} | ConvertTo-Json -Compress
