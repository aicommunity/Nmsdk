$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$target=$control+'\packet-readiness324-technical-export-01'
if(Test-Path -LiteralPath $target){throw 'export_not_fresh'}
$files=[ordered]@{}
foreach($attempt in @('01','02','03')){
    $ownerPath=$control+'\packet-readiness324-source-owner-'+$attempt+'\result.json'
    $owner=([string](Get-Content -LiteralPath $ownerPath -Raw))|ConvertFrom-Json
    if(-not ($owner.finished -and $owner.owned_job.all_processes_closed)){throw 'source_job_not_closed'}
    if($attempt -eq '03' -and -not ($owner.complete -and $owner.owned_job.returncode -eq 0 -and
        -not $owner.owned_job.descendants_terminated)){throw 'third_source_not_accepted'}
    $review=$data+'\Reviews\packet-readiness324-source-'+$attempt
    $job=$data+'\Reviews\packet-readiness324-source-job-'+$attempt
    $files[$attempt+'-owner.json']=$ownerPath
    $files[$attempt+'-verification.json']=$review+'\verification.json'
    $files[$attempt+'-source-tests.log']=$review+'\source-tests.log'
    $files[$attempt+'-job.json']=$job+'\result.json'
    $files[$attempt+'-process.json']=$job+'\owned-process.json'
    $files[$attempt+'-request.json']=$job+'\request.json'
    $files[$attempt+'-source.json']=$control+'\packet-readiness324-source-'+$attempt+'\source.json'
}
$files['native13-independent-reading.json']=$data+'\Reviews\closed-native13-small-reading324-01\verification.json'
$files['native13-result.json']=$data+'\NativeChecks\bank-targeted13-4429c5d8-01\result.json'
$files['native13-process.json']=$data+'\NativeChecks\bank-targeted13-4429c5d8-01\native-gate\process\result.json'
$files['native13-pointer.json']=$data+'\Seals\bank-targeted13-4429c5d8-01\pointer.archive.json'
New-Item -ItemType Directory -Path $target|Out-Null
$records=@()
foreach($name in $files.Keys){
    $source=$files[$name];$size=(Get-Item -LiteralPath $source).Length
    if($size -gt 1048576){throw 'technical_file_too_large'}
    $hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    $destination=Join-Path $target $name
    Copy-Item -LiteralPath $source -Destination $destination -ErrorAction Stop
    if((Get-Item -LiteralPath $destination).Length -ne $size -or
        (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'export_mismatch'}
    $records+=@{name=$name;source=$source;bytes=$size;sha256=$hash}
}
[IO.File]::WriteAllText(($target+'\manifest.json'),((@{kind='axone_source324_and_closed_native13_technical_export';files=$records;models_executed=$false}|ConvertTo-Json -Depth 5)+"`n"),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{target=$target;files=$records.Count;bytes=($records.bytes|Measure-Object -Sum).Sum}|ConvertTo-Json -Compress
