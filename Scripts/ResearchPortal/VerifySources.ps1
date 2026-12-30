#requires -Version 7.3
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$SourceRoot,
    [Parameter(Mandatory)][string]$ReviewRoot,
    [Parameter(Mandatory)][string]$IrisZip
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-ArchiveData([bool]$Condition, [string]$Reason) {
    if (!$Condition) { throw $Reason }
}

function Get-ArchiveDigest([byte[]]$Data) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Data))
}

function Read-ArchiveEntry([IO.Compression.ZipArchive]$Archive, [string]$Name) {
    $entry = $Archive.GetEntry($Name)
    Assert-ArchiveData ($null -ne $entry -and $entry.Length -gt 0 -and $entry.Length -le 1048576) "Invalid entry $Name"
    $stream = $entry.Open()
    try {
        $data = [byte[]]::new($entry.Length)
        $stream.ReadExactly($data)
        return ,$data
    } finally { $stream.Dispose() }
}

# This fixed baseline is intentionally narrow. No external files are extracted.
Assert-ArchiveData ([BitConverter]::IsLittleEndian) 'Expected a little-endian host'
$SourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path
$ReviewRoot = (Resolve-Path -LiteralPath $ReviewRoot).Path
$IrisZip = (Resolve-Path -LiteralPath $IrisZip).Path
$paths = [ordered]@{
    'Fig5.npz'      = Join-Path $SourceRoot 'Docs/Audit/Neuron-Models-Comparison/Reference-Neuron/Signals/Fig5.npz'
    'Fig5.dat'      = Join-Path $SourceRoot 'Bin/Configs/NeuronLab/References/Fig5.dat'
    'fig5.csv'      = Join-Path $ReviewRoot 'fig5.csv'
    'Iris2022.json' = Join-Path $ReviewRoot 'Iris2022.json'
    'Iris.zip'      = $IrisZip
}
$hashes = [ordered]@{}
foreach ($item in $paths.GetEnumerator()) { $hashes[$item.Key] = (Get-FileHash -LiteralPath $item.Value -Algorithm SHA256).Hash }
Assert-ArchiveData ($hashes['Fig5.npz'] -eq 'f259d97ce94dc76ba174f3129fc05199f1aaf2fe2e8868c5be3a12dc305612e3') 'Unexpected source NPZ'
Assert-ArchiveData ($hashes['Iris.zip'] -eq 'cd8823a6971eb939d1b3b0cda411c3c14217228833449d6e8bac705b6a832119') 'Unexpected Iris ZIP'

$npz = [IO.Compression.ZipFile]::OpenRead($paths['Fig5.npz'])
$arrays = @{}
try {
    $widths = @{tick_clock = 2; 'CSNM.Output' = 3; 'IaF.Output' = 3; 'PGenerator.Output' = 1}
    foreach ($key in $widths.Keys) {
        $a = Read-ArchiveEntry $npz "$key.npy"
        $header = [Text.Encoding]::ASCII.GetString($a, 10, [BitConverter]::ToUInt16($a, 8))
        $width = $widths[$key]
        Assert-ArchiveData ($header.Length -eq 118 -and $header.Contains("'descr': '<f8'") -and
            $header.Contains("'fortran_order': False") -and $header.Contains("'shape': (3200, $width)") -and
            $a.Length -eq 128 + 3200 * 8 * $width) "Unexpected NPY layout for $key"
        $arrays[$key] = $a
    }
} finally { $npz.Dispose() }

$csv = Import-Csv -LiteralPath $paths['fig5.csv']
Assert-ArchiveData ($csv.Count -eq 3200) 'Wrong row count in fig5.csv'
$raw = [byte[]]::new(3200 * 72)
for ($i = 0; $i -lt 3200; $i++) {
    $t = [BitConverter]::ToDouble($arrays.tick_clock, 136 + 16 * $i)
    $offset = 72 * $i
    [Array]::Copy([BitConverter]::GetBytes($t), 0, $raw, $offset, 8)
    [Array]::Copy([BitConverter]::GetBytes($t + 0.000125), 0, $raw, $offset + 8, 8)
    [Array]::Copy($arrays['CSNM.Output'], 128 + 24 * $i, $raw, $offset + 16, 24)
    [Array]::Copy($arrays['IaF.Output'], 128 + 24 * $i, $raw, $offset + 40, 24)
    [Array]::Copy($arrays['PGenerator.Output'], 128 + 8 * $i, $raw, $offset + 64, 8)
    $row = $csv[$i]
    Assert-ArchiveData ($row.step -ceq [string]$i -and $row.t0_ms -and $row.t1_ms -and
        [Math]::Abs([double]$row.t0_ms - $i / 8.0) -lt 1e-9 -and
        [Math]::Abs([double]$row.t1_ms - ($i + 1) / 8.0) -lt 1e-9 -and
        [double]$row.CSNM -eq [BitConverter]::ToDouble($raw, $offset + 16) -and
        [double]$row.IaF -eq [BitConverter]::ToDouble($raw, $offset + 40)) "Fig5 CSV row $i"
}
$hashes['Fig5.raw'] = Get-ArchiveDigest $raw
Assert-ArchiveData ($hashes['Fig5.raw'] -eq 'a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e') 'Changed Fig5 matrix'
$stream = [IO.File]::OpenRead($paths['Fig5.dat'])
try {
    $prefix = [byte[]]::new(4)
    $stream.ReadExactly($prefix)
    [Array]::Reverse($prefix)
    Assert-ArchiveData ([BitConverter]::ToUInt32($prefix, 0) -eq $raw.Length) 'Unexpected DAT header'
    $zlib = [IO.Compression.ZLibStream]::new($stream, [IO.Compression.CompressionMode]::Decompress)
    try {
        $trace = [byte[]]::new($raw.Length)
        $zlib.ReadExactly($trace)
        Assert-ArchiveData ($zlib.ReadByte() -eq -1 -and (Get-ArchiveDigest $trace) -eq $hashes['Fig5.raw']) 'NPZ and DAT differ'
    } finally { $zlib.Dispose() }
} finally { $stream.Dispose() }

$archive = [IO.Compression.ZipFile]::OpenRead($IrisZip)
try {
    $bytes = Read-ArchiveEntry $archive 'Data/author-stages.json'
    $author = [Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json -AsHashtable
} finally { $archive.Dispose() }
$review = Get-Content -LiteralPath $paths['Iris2022.json'] -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
$catalog = Get-Content -LiteralPath (Join-Path $SourceRoot 'Bin/Configs/StructuralTraining/Catalog/catalog.json') -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
$profiles = @($catalog.projects | Where-Object { $_.name -eq 'Iris2022' })
Assert-ArchiveData ($profiles.Count -eq 1 -and $profiles[0].recorded.Count -eq 14 -and
    $review.Count -eq 14 -and $author.Count -eq 14) 'Missing or duplicate Iris2022 data'
$canonical = ''
for ($i = 0; $i -lt 14; $i++) {
    $a = $author[$i]
    $b = $profiles[0].recorded[$i]
    $c = $review[$i]
    Assert-ArchiveData ($a.D.Count -eq 5 -and $a.S.Count -eq 5 -and $a.bits -cmatch '^[01]{150}$' -and
        ($a.D -join ',') -ceq ($b.D -join ',') -and ($a.S -join ',') -ceq ($b.S -join ',') -and
        (($a.D + $a.S) -join ',') -ceq ($c.graph -join ',') -and $a.bits -ceq $b.bits -and
        $a.bits -ceq $c.bits) "Iris2022 stage $($i + 1)"
    $canonical += ($a.D -join ',') + '|' + ($a.S -join ',') + '|' + $a.bits + "`n"
}
$hashes['Iris.canonical'] = Get-ArchiveDigest ([Text.Encoding]::ASCII.GetBytes($canonical))
Assert-ArchiveData ($hashes['Iris.canonical'] -eq '79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31') 'Changed Iris responses or structure'
[ordered]@{
    status = 'passed'
    expectedSourceRevision = '82e3b681dfa4e1d2bab7af6d856df8d33d6b8011'
    expectedBinRevision = '4bc107c46bc7ecf49db10dfe73519f011d32b0d0'
    fig5 = [ordered]@{rows = 3200; columns = 9; comparedCsvPotentials = 6400}
    iris = [ordered]@{stages = 14; structureValues = 140; comparedResponses = 2100}
    sha256 = $hashes
} | ConvertTo-Json -Depth 4
