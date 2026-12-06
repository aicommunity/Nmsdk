$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$ctl='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'bank-sdk287-publication-01'
$ownerPath=Join-Path $ctl 'bank-sdk287-artifacts-owner-01\result.json'
if((Get-Item -LiteralPath $ownerPath).Length -gt 1MB){throw 'oversize owner'}
$v=[IO.File]::ReadAllText($ownerPath)|ConvertFrom-Json
if(-not($v.finished -and $v.complete -and $v.owned_job.all_processes_closed) -or $v.owned_job.returncode -ne 0 -or $v.owned_job.descendants_terminated){throw 'artifact owner not accepted'}
$entries=@(
 @('source.json',(Join-Path $ctl 'bank-sdk287-artifacts-source-01\source.json')),
 @('owner.json',$ownerPath),
 @('verification.json',(Join-Path $data 'Reviews\bank-sdk287-artifacts-01\verification.json')),
 @('source-tests.log',(Join-Path $data 'Reviews\bank-sdk287-artifacts-01\source-tests.log')),
 @('diagnostic-contract.json',(Join-Path $data 'Reviews\bank-sdk287-artifacts-01\diagnostic-contract.json')),
 @('job.json',(Join-Path $data 'Reviews\bank-sdk287-artifacts-job-01\result.json')),
 @('build-owner.json',(Join-Path $ctl 'bank-sdk286-owner-01\result.json')),
 @('build-controller.json',(Join-Path $ctl 'bank-sdk286-owner-01\build-controller\result.json')),
 @('build-inventory.log',(Join-Path $ctl 'bank-sdk286-owner-01\build-controller\native-inventory.stdout.log')),
 @('build-profile.json',(Join-Path $data 'Builds\build-axone-bank-4429c5d8-01\build-result.json')),
 @('build-job.json',(Join-Path $data 'Reviews\bank-sdk286-build-01\result.json')),
 @('build-process.json',(Join-Path $data 'Reviews\bank-sdk286-build-01\owned-process.json')),
 @('build-request.json',(Join-Path $data 'Reviews\bank-sdk286-build-01\request.json')),
 @('build-original-observer.json',(Join-Path $ctl 'bank-sdk286-owner-01\auxiliary-observer.json')),
 @('build-companion.json',(Join-Path $ctl 'bank-sdk286-query-observer-01\result.json')),
 @('build-companion-owner.json',(Join-Path $ctl 'bank-sdk286-observer-owner-01\result.json'))
)
if(Test-Path -LiteralPath $out){throw 'publication exists'}
$null=New-Item -ItemType Directory -Path $out
$rows=@()
foreach($entry in $entries){
 $item=Get-Item -LiteralPath $entry[1]
 if($item.Length -gt 1MB){throw 'oversize receipt'}
 $hash=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
 $target=Join-Path $out $entry[0]
 $stream=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$raw=[IO.File]::ReadAllBytes($item.FullName);$stream.Write($raw,0,$raw.Length)}finally{$stream.Dispose()}
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'copy mismatch'}
 $rows += [ordered]@{name=$entry[0];source=$item.FullName;bytes=$item.Length;sha256=$hash}
}
$manifest=[ordered]@{kind='axone_bank_targeted_artifact_transport_manifest';observed_utc=[DateTime]::UtcNow.ToString('o');files=$rows;models_executed=$false}
$path=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($path,($manifest|ConvertTo-Json -Depth 5)+[char]10,[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;bytes=($rows|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
