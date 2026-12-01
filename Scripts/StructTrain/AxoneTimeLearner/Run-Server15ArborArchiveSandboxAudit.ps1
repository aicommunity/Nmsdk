[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ConfigurationPath,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ConfigurationSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
if((Get-FileHash -LiteralPath $ConfigurationPath).Hash -ne $ConfigurationSha256){throw 'Audit configuration changed'}
$config=Get-Content -LiteralPath $ConfigurationPath -Raw|ConvertFrom-Json
if($config.kind -ne 'axone_arbor_archive_sandbox_audit_configuration' -or $config.schema_version -ne 1 -or
    $config.diagnostic_failed_gate -ne $true -or $config.full_P8_accepted -ne $false -or
    $config.native_source_commit -ne 'fd4d786bbddd3f9d7ea1bbe9761751100a5ef7b2'){throw 'Exact diagnostic scope required'}
$control='C:\Projects\nmsdk-axone-control';$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$reader="$control\Analyze-Server15ArborArchiveSandbox-v1.py";$seal="$control\Seal-Server15Attempt-arbor-independent-v1.py"
if((Get-FileHash -LiteralPath $reader).Hash.ToLowerInvariant() -ne $config.reader_sha256 -or
    (Get-FileHash -LiteralPath $seal).Hash.ToLowerInvariant() -ne $config.archive_adapter_sha256){throw 'Registered analysis tools changed'}
$data=$config.data_root;$pointer=Join-Path $data $config.native_pointer_relative;$output="$data\Experiments\$($config.id)"
$parent=Get-Content -LiteralPath $pointer -Raw|ConvertFrom-Json
if($parent.manifest.sha256 -ne $config.native_manifest_sha256){throw 'Native parent changed'}
if(Test-Path -LiteralPath $output){throw 'Fresh independent analysis namespace required'}
& $python -I -S -B $reader --data-root $data --archive-id $config.archive_id --gate-pointer $pointer `
    --archive-adapter $seal --archive-adapter-sha256 $config.archive_adapter_sha256 `
    --reader-source-commit $config.reader_source_commit --diagnostic-failed-gate --output $output
$auditExit=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Independent reader has no terminal record'}
Copy-Item -LiteralPath $ConfigurationPath -Destination "$output\configuration.json"
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $config.archive_id --attempt $output --role analysis --seal-id $config.id
if($LASTEXITCODE){throw 'Independent analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $config.archive_id --verify-pointer "$data\Seals\$($config.id)\pointer.archive.json"
if($LASTEXITCODE -or $auditExit){throw 'Independent archive/sandbox audit failed; primary native data unchanged'}
$result=Get-Content -LiteralPath "$output\result.json" -Raw|ConvertFrom-Json
if($result.analysis_complete -ne $true -or $result.overall_native_gate_passed -ne $false -or
   $result.full_P8_accepted -ne $false -or $result.selected_native_cases -ne $config.selected_native_cases -or
   $result.selected_trace_cases -ne $config.selected_trace_cases -or $result.raw_windows -ne $config.expected_raw_windows -or
   $result.raw_samples -ne $config.expected_raw_samples){throw 'Independent scope or coverage disagrees with configuration'}
