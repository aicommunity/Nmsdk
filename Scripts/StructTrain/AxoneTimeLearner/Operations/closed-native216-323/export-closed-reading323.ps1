$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$target=$control+'\closed-native216323-export-01'
if(Test-Path -LiteralPath $target){throw 'export_not_fresh'}
$owner=([string](Get-Content -LiteralPath ($control+'\closed-native216323-owner-01\result.json') -Raw))|ConvertFrom-Json
if(-not ($owner.finished -and $owner.complete -and $owner.owned_job.all_processes_closed -and
    $owner.owned_job.returncode -eq 0 -and -not $owner.owned_job.descendants_terminated)){throw 'reader_owner_not_accepted'}
$files=[ordered]@{
    'reader-owner.json'=($control+'\closed-native216323-owner-01\result.json')
    'verification.json'=($data+'\Reviews\closed-native216323-reading-01\verification.json')
    'failure-excerpts.json'=($data+'\Reviews\closed-native216323-reading-01\failure-excerpts.json')
    'reader-job.json'=($data+'\Reviews\closed-native216323-job-01\result.json')
    'reader-process.json'=($data+'\Reviews\closed-native216323-job-01\owned-process.json')
    'reader-request.json'=($data+'\Reviews\closed-native216323-job-01\request.json')
    'reader-source.json'=($control+'\closed-native216323-source-01\source.json')
    'native-result.json'=($data+'\NativeChecks\shared-training-foundations216-3fad7436-01\result.json')
    'native-process.json'=($data+'\NativeChecks\shared-training-foundations216-3fad7436-01\native-gate\process\result.json')
    'native-outer-job.json'=($data+'\Reviews\shared-training-foundations216-3fad7436-01\result.json')
    'archive-pointer.json'=($data+'\Seals\shared-training-foundations216-3fad7436-01\pointer.archive.json')
}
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
[IO.File]::WriteAllText(($target+'\manifest.json'),((@{kind='axone_closed_native216323_technical_export';files=$records;models_executed=$false}|ConvertTo-Json -Depth 5)+"`n"),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{target=$target;files=$records.Count;bytes=($records.bytes|Measure-Object -Sum).Sum}|ConvertTo-Json -Compress
