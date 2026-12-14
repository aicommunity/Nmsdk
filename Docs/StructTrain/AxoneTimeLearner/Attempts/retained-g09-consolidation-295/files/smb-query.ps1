$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$out='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\retained-g09-smb295-01'
if(Test-Path -LiteralPath $out){throw 'fresh_query_output'}
$rows=@(Get-SmbOpenFile | Where-Object {$_.ClientComputerName -match '10\.245\.1\.14|RYZEN7-5825U'} | Select-Object -First 40 FileId,SessionId,ClientComputerName,ClientUserName,Path)
$value=[ordered]@{kind='axone_retained_g09_server15_smb_readonly_query';utc=[DateTime]::UtcNow.ToString('o');client='10.245.1.14';files=$rows;native_executed=$false;smb_files_closed=$false;mapping_changed=$false;client_process_owner_identified=$false}
$raw=(($value|ConvertTo-Json -Depth 4)+[char]10)
if([Text.Encoding]::UTF8.GetByteCount($raw) -gt 65536){throw 'output_budget'}
New-Item -ItemType Directory -Path $out|Out-Null
$path=Join-Path $out 'query.json';[IO.File]::WriteAllText($path,$raw,[Text.UTF8Encoding]::new($false))
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $out 'query.ps1')
[pscustomobject]@{files=$rows.Count;query_bytes=(Get-Item -LiteralPath $path).Length;query_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
