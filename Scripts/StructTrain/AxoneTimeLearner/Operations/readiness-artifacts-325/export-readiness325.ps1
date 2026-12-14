$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$target=$control+'\readiness325-technical-export-01'
if(Test-Path -LiteralPath $target){throw 'export_not_fresh'}
foreach($name in @('packet-ready-sdk322-owner-02','packet-readiness324-artifacts-owner-01','bank13-diagnostics325-owner-01','bank13-diagnostics325-owner-02')){
    $owner=([string](Get-Content -LiteralPath ($control+'\'+$name+'\result.json') -Raw))|ConvertFrom-Json
    if(-not ($owner.finished -and $owner.complete)){throw 'owner_not_accepted'}
}
$files=[ordered]@{
    'build-owner.json'=($control+'\packet-ready-sdk322-owner-02\result.json')
    'build-controller.json'=($control+'\packet-ready-sdk322-owner-02\build-controller\result.json')
    'build-auxiliary-observer.json'=($control+'\packet-ready-sdk322-owner-02\auxiliary-observer.json')
    'build-result.json'=($data+'\Builds\build-axone-packet-ready-686dbaf1-01\build-result.json')
    'build-job.json'=($data+'\Reviews\packet-ready-sdk322-build-01\result.json')
    'build-process.json'=($data+'\Reviews\packet-ready-sdk322-build-01\owned-process.json')
    'build-request.json'=($data+'\Reviews\packet-ready-sdk322-build-01\request.json')
    'linked-inventory.log'=($control+'\packet-ready-sdk322-owner-02\build-controller\native-inventory.stdout.log')
    'artifact-proof.json'=($data+'\Reviews\packet-readiness324-artifacts-01\verification.json')
    'artifact-owner.json'=($control+'\packet-readiness324-artifacts-owner-01\result.json')
    'artifact-job.json'=($data+'\Reviews\packet-readiness324-artifacts-job-01\result.json')
    'artifact-process.json'=($data+'\Reviews\packet-readiness324-artifacts-job-01\owned-process.json')
    'artifact-request.json'=($data+'\Reviews\packet-readiness324-artifacts-job-01\request.json')
    'artifact-source.json'=($control+'\readiness325-artifacts-source-01\source.json')
}
foreach($attempt in @('01','02')){
    $files['bank-'+$attempt+'-proof.json']=$data+'\Reviews\bank13-diagnostics325-'+$attempt+'\verification.json'
    $files['bank-'+$attempt+'-owner.json']=$control+'\bank13-diagnostics325-owner-'+$attempt+'\result.json'
    $files['bank-'+$attempt+'-job.json']=$data+'\Reviews\bank13-diagnostics325-job-'+$attempt+'\result.json'
    $files['bank-'+$attempt+'-process.json']=$data+'\Reviews\bank13-diagnostics325-job-'+$attempt+'\owned-process.json'
    $files['bank-'+$attempt+'-source.json']=$control+'\bank13-diagnostics325-source-'+$attempt+'\source.json'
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
[IO.File]::WriteAllText(($target+'\manifest.json'),((@{kind='axone_readiness325_closed_technical_export';files=$records;models_executed=$false}|ConvertTo-Json -Depth 5)+"`n"),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{target=$target;files=$records.Count;bytes=($records.bytes|Measure-Object -Sum).Sum}|ConvertTo-Json -Compress
