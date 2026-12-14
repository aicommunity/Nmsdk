$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$review='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\packet-readiness321-source-02'
$job='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\packet-readiness321-job-02'
$target=Join-Path $control 'packet-readiness321-closed-export-01'
if(Test-Path -LiteralPath $target){throw 'export_not_fresh'}
$owner=([string](Get-Content -LiteralPath ($control+'\packet-readiness321-owner-02\result.json') -Raw))|ConvertFrom-Json
if(-not ($owner.finished -and $owner.complete -and $owner.owned_job.all_processes_closed -and
    $owner.owned_job.returncode -eq 0 -and -not $owner.owned_job.descendants_terminated)){throw 'source_owner_not_accepted'}
$files=[ordered]@{
    'source-owner.json'=($control+'\packet-readiness321-owner-02\result.json')
    'verification.json'=($review+'\verification.json')
    'owned-job.json'=($job+'\result.json')
    'owned-process.json'=($job+'\owned-process.json')
    'request.json'=($job+'\request.json')
    'limits-before-exec.json'=($job+'\limits-before-exec.json')
    'limits-after.json'=($job+'\limits-after.json')
}
foreach($unit in @('AxoneArborInterleavedTraining','Test_PulseLib_AxoneNativeProbe')){
    foreach($name in @('syntax.json','syntax.rsp','syntax.cmd','stdout.log','stderr.log')){
        $files[$unit+'-'+$name]=$review+'\'+$unit+'\'+$name
    }
}
New-Item -ItemType Directory -Path $target|Out-Null
$records=@()
foreach($name in $files.Keys){
    $source=$files[$name]
    $size=(Get-Item -LiteralPath $source).Length
    if($size -gt 1048576){throw 'technical_file_too_large'}
    $hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    $destination=Join-Path $target $name
    Copy-Item -LiteralPath $source -Destination $destination -ErrorAction Stop
    if((Get-Item -LiteralPath $destination).Length -ne $size -or
        (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'export_mismatch'}
    $records+=@{name=$name;source=$source;bytes=$size;sha256=$hash}
}
$manifest=@{kind='axone_closed_source321_technical_export';files=$records;models_executed=$false}
[IO.File]::WriteAllText(($target+'\manifest.json'),(($manifest|ConvertTo-Json -Depth 5)+"`n"),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{target=$target;files=$records.Count;bytes=($records.bytes|Measure-Object -Sum).Sum}|ConvertTo-Json -Compress
