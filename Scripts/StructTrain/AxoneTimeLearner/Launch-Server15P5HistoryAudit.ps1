[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$DriverSourceCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$out="$control\p5-history-cache-audit-02"
if(Test-Path -LiteralPath $out){throw 'Fresh audit controller namespace required'}
$reader="$control\Analyze-Server15LocalM4Study-history-cache-v1.py";$driver="$control\Repair-Server15P5HistoryAudit-v2.ps1"
if((Get-FileHash -LiteralPath $reader).Hash -ne '68A79E3C4E9B663116E5083C3CF91B249089F387D790E29EC6E28296A8AA279C' -or
    (Get-FileHash -LiteralPath $driver).Hash -ne 'A49966075B0BC5138A78A23FBAC61E61F1838681C076BACA1313E8FF5DB1F9DB'){
    throw 'Registered repair producer changed'
}
$tokens=$null;$errors=$null
[Management.Automation.Language.Parser]::ParseFile($driver,[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw 'Invalid repair driver syntax'}
& 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -I -S -B -c "import ast,pathlib;ast.parse(pathlib.Path(r'C:\Projects\nmsdk-axone-control\Analyze-Server15LocalM4Study-history-cache-v1.py').read_bytes())"
if($LASTEXITCODE){throw 'Invalid repaired reader syntax'}
New-Item -ItemType Directory -Path $out|Out-Null
$wrapper=@'
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$out='C:\Projects\nmsdk-axone-control\p5-history-cache-audit-02'
$s=@{kind='axone_p5_history_cache_reanalysis';schema_version=1;process_id=$PID;
    reader_source_commit='ebe73005a0da134be5e1e5810caa726bce8381b3';native_source_commit='0a8795faaffcb0b01921334ae2c899b70ce8da05';
    started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;model_reexecuted=$false}
$s|ConvertTo-Json|Set-Content -LiteralPath "$out\state.json" -Encoding UTF8
try {
    & 'C:\Projects\nmsdk-axone-control\Repair-Server15P5HistoryAudit-v2.ps1' -ReaderCommit 'ebe73005a0da134be5e1e5810caa726bce8381b3' `
        -ReaderSha256 '68a79e3c4e9b663116e5083c3cf91b249089f387d790e29ec6e28296a8aa279c' *> "$out\controller.log"
    $s.complete=$true
} catch {$s.error=$_.Exception.Message;$_|Out-String|Add-Content -LiteralPath "$out\controller.log"}
finally {$s.finished=$true;$s.finished_utc=[DateTime]::UtcNow.ToString('o');$s|ConvertTo-Json|Set-Content -LiteralPath "$out\state.json" -Encoding UTF8}
'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
$created=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $encoded";CurrentDirectory=$control}
if($created.ReturnValue -ne 0){throw 'Repair worker creation failed'}
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($created.ProcessId)"
@{kind='axone_p5_history_cache_reanalysis_launch';schema_version=1;process_id=$created.ProcessId;
    process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');
    reader_source_commit='ebe73005a0da134be5e1e5810caa726bce8381b3';driver_source_commit=$DriverSourceCommit;
    reader_sha256='68a79e3c4e9b663116e5083c3cf91b249089f387d790e29ec6e28296a8aa279c';wrapper=$wrapper;model_reexecuted=$false;
    launch_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 7|Set-Content -LiteralPath "$out\launch.json" -Encoding UTF8
@{started=$true;process_id=$created.ProcessId;process_creation_utc=$process.CreationDate.ToUniversalTime().ToString('o');model_reexecuted=$false}|ConvertTo-Json -Compress
