$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$out='C:\Projects\nmsdk-axone-control\axon-wiring281-publication-01'
$null=New-Item -ItemType Directory -Path $out -ErrorAction Stop
$paths=@(
 'C:\Projects\nmsdk-axone-control\axon-wiring281-audit-owner-01\result.json',
 'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\axon-wiring281-all260-01\verification.json',
 'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\axon-wiring281-all260-01\source-tests.log',
 'C:\Projects\nmsdk-axone-control\axon-wiring281-audit-source-01\source.json',
 'C:\Projects\nmsdk-axone-control\axon-wiring281-discovery-source-01\source.json',
 'C:\Projects\nmsdk-axone-control\AX234-Axon-Wiring-281-Discovery-n15-01.stderr.log')
$names=@('audit-owner.json','audit-verification.json','source-tests.log','audit-source.json','discovery-source.json','discovery-task01.stderr.log')
$rows=@()
for($i=0;$i -lt $paths.Count;$i++){
 $item=Get-Item -LiteralPath $paths[$i]
 if($item.Length -gt 1MB){throw 'oversize'}
 $target=Join-Path $out $names[$i]
 Copy-Item -LiteralPath $paths[$i] -Destination $target -ErrorAction Stop
 $rows +=[ordered]@{name=$names[$i];source=$paths[$i];bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$discovery='C:\Projects\nmsdk-axone-control\axon-wiring281-discovery-owner-01\result.json'
if((Get-Item -LiteralPath $discovery).Length -gt 1MB){throw 'oversize'}
$d=[IO.File]::ReadAllText($discovery)|ConvertFrom-Json
$service=New-Object -ComObject 'Schedule.Service'
$service.Connect()
$folder=$service.GetFolder('\')
$task01=$folder.GetTask('AX234-Axon-Wiring-281-Discovery-n15-01')
$task02=$folder.GetTask('AX234-Axon-Wiring-281-Discovery-n15-02')
$receipt=[ordered]@{
 kind='axone_archived_wiring_discovery_receipt';finished=$d.finished;complete=$d.complete;models_executed=$false
 job=$d.owned_job;producer=$d.verification.producer_root;archive_reference=$d.verification.archive_reference
 nodes=$d.verification.nodes;bindings=$d.verification.bindings
 task01=[ordered]@{state=$task01.State;last_result=$task01.LastTaskResult;refusal='missing_manifest_before_owner_and_job_creation'}
 task02=[ordered]@{state=$task02.State;last_result=$task02.LastTaskResult}
 original_owner=[ordered]@{path=$discovery;bytes=(Get-Item -LiteralPath $discovery).Length;sha256=(Get-FileHash -LiteralPath $discovery -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$receiptPath=Join-Path $out 'discovery-receipt.json'
[IO.File]::WriteAllText($receiptPath,($receipt|ConvertTo-Json -Depth 7)+[char]10,[Text.UTF8Encoding]::new($false))
$rows +=[ordered]@{name='discovery-receipt.json';source=$receiptPath;bytes=(Get-Item -LiteralPath $receiptPath).Length;sha256=(Get-FileHash -LiteralPath $receiptPath -Algorithm SHA256).Hash.ToLowerInvariant()}
$manifest=[ordered]@{kind='axone_archived_wiring_transport_manifest';files=$rows}
$path=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($path,($manifest|ConvertTo-Json -Depth 6)+[char]10,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{
 files=$rows.Count;total_bytes=($rows|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum
 manifest_bytes=(Get-Item -LiteralPath $path).Length
 manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
 audit_verification=$rows[1]
}|ConvertTo-Json -Depth 3
