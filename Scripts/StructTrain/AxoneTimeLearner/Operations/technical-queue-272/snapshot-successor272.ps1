$ProgressPreference='SilentlyContinue';$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$root='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $root 'successor272-readback-01';if(Test-Path -LiteralPath $out){throw 'readback_not_fresh'}
$null=New-Item -ItemType Directory -Path $out
$spec=@'
C|technical-queue272-source-qualification-01\result.json|source-checks
C|technical-queue272-source-owner-01\result.json|source-owner
E|Reviews\technical-queue272-source-qualification-01\result.json|source-job
E|Reviews\technical-queue272-source-tests-01\result.json|tests-job
E|Reviews\technical-queue272-source-tests-01\tests.json|tests50
E|Reviews\technical-queue272-source-tests-01\idle-fence-fixture\job\result.json|idle-fixture-job
E|Reviews\technical-queue272-source-tests-01\child-fence-fixture\job\result.json|child-fixture-job
C|technical-queue272-source-01\source.json|source01
C|technical-queue272-handoff-owner-01\result.json|handoff-owner
C|technical-queue272-fence-01\result.json|fence
C|technical-queue272-fence-01\tickets-inventory.json|tickets
C|technical-queue272-fence-01\claims-inventory.json|claims
C|technical-queue272-fence-01\queue250-predecessor.json|predecessor
E|Reviews\technical-queue272-fence-01\result.json|fence-job
C|peer-main-queue272-authority-n15-01\result.json|authority-progress
C|interleaved-sdk269-build-owner-03\result.json|sdk195-original-owner
C|interleaved-sdk269-build-owner-03\build-controller\result.json|sdk195-built-controller
E|Reviews\build-axone-admission-732244a2-01\result.json|sdk195-original-job
E|Builds\build-axone-admission-732244a2-01\build-result.json|sdk195-build
C|interleaved-sdk269-auxiliary-observer-03\result.json|sdk195-auxiliary-observer
E|Reviews\interleaved195270-artifact-admission-02\verification.json|sdk195-artifact-admission
E|Reviews\interleaved195270-artifact-admission-02\result.json|sdk195-artifact-job
C|interleaved195270-native-owner-02\result.json|native195-waiting
'@
$records=@(foreach($line in ($spec -split '\r?\n')){
    $row=$line.Split('|');$base=if($row[0] -eq 'C'){$root}else{$data}
    $src=Join-Path $base $row[1];$name='successor272-'+$row[2]+'.json';$dst=Join-Path $out $name
    if((Get-Item -LiteralPath $src).Length -gt 1MB){throw 'source_budget'}
    $bytes=[IO.File]::ReadAllBytes($src)
    $null=[Text.Encoding]::UTF8.GetString($bytes).TrimStart([char]0xFEFF)|ConvertFrom-Json
    [IO.File]::WriteAllBytes($dst,$bytes)
    [ordered]@{name=$name;source=$src;bytes=$bytes.Length;sha256=(Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()}
})
$manifest=Join-Path $out 'successor272-transport-manifest01.json'
[IO.File]::WriteAllText($manifest,([ordered]@{kind='axone_successor272_metadata_readback';models_executed_by_snapshot=$false;files=$records}|ConvertTo-Json -Depth 4)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$records.Count;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
