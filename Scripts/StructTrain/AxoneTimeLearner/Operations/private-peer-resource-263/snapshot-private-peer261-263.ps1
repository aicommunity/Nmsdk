Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
function Read-Receipt([string]$path){
    for($attempt=0;$attempt -lt 20;$attempt++){
        $stream=[IO.File]::Open($path,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$memory=New-Object IO.MemoryStream
        try{$stream.CopyTo($memory);$raw=$memory.ToArray()}finally{$stream.Dispose();$memory.Dispose()}
        try{$value=[Text.Encoding]::UTF8.GetString($raw).TrimStart([char]0xFEFF)|ConvertFrom-Json;break}catch{if($attempt -eq 19){throw ($path+': '+$_.Exception.Message)};Start-Sleep -Milliseconds 100}
    }
    $hash=[Security.Cryptography.SHA256]::Create()
    try{$sha=[BitConverter]::ToString($hash.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}finally{$hash.Dispose()}
    [pscustomobject]@{raw=$raw;value=$value;record=@{path=$path;bytes=$raw.Length;sha256=$sha}}
}
$a=Read-Receipt ($ctl+'\private-peer-native262-source-qualification-01\result.json')
$b=Read-Receipt ($ctl+'\private-peer-native263-source-qualification-01\result.json')
foreach($q in @($a,$b)){if(-not $q.value.finished -or -not $q.value.complete -or $q.value.checks.tests_run -ne 18){throw 'source18_not_accepted'}}
$output=Join-Path $ctl 'private-peer-sdk261-native263-readback-01';if(Test-Path -LiteralPath $output){throw 'fresh_snapshot_required'}
New-Item -ItemType Directory -Path $output|Out-Null
$inputs=@(
    @(($ctl+'\private-peer-sdk261-source-01\source.json'),'private-sdk261-source-manifest-01.json'),
    @(($ctl+'\private-peer-sdk261-source-01\preflight.json'),'private-sdk261-source-preflight-01.json'),
    @(($ctl+'\private-peer-sdk261-observer-source-01\source.json'),'private-sdk261-observer-manifest-01.json'),
    @(($ctl+'\private-peer-sdk261-build-owner-01\result.json'),'private-sdk261-prestart-resource-refusal-01.json'),
    @(($ctl+'\private-peer-sdk261-auxiliary-observer-01\result.json'),'private-sdk261-observer-no-build-01.json'),
    @(($data+'\Setup\prepare-axone-admission-ce7def2e-01\initialization.json'),'private-sdk261-preparation-complete-01.json'),
    @(($data+'\Reviews\prepare-axone-admission-ce7def2e-01\result.json'),'private-sdk261-preparation-owned-job-01.json'),
    @(($ctl+'\private-peer-native262-source-01\source.json'),'private-native262-source-manifest-01.json'),
    @(($ctl+'\private-peer-native262-source-qualification-01\result.json'),'private-native262-source-acceptance-01.json'),
    @(($data+'\Reviews\private-peer-native262-source-checks-01\checks.json'),'private-native262-source-checks-01.json'),
    @(($data+'\Reviews\private-peer-native262-source-checks-01\result.json'),'private-native262-source-owned-job-01.json'),
    @(($ctl+'\private-peer-sdk261-resource-source-01\source.json'),'private-sdk263-resource-source-manifest-01.json'),
    @(($ctl+'\private-peer-sdk261-resource-source-01\preflight.json'),'private-sdk263-resource-preflight-01.json'),
    @(($ctl+'\private-peer-sdk261-observer-source-02\source.json'),'private-sdk263-observer-source-manifest-02.json'),
    @(($ctl+'\private-peer-sdk261-build-owner-02\result.json'),'private-sdk263-resource-owner-progress-01.json'),
    @(($ctl+'\private-peer-sdk261-auxiliary-observer-02\result.json'),'private-sdk263-observer-progress-02.json'),
    @(($ctl+'\private-peer-native263-source-01\source.json'),'private-native263-source-manifest-01.json'),
    @(($ctl+'\private-peer-native263-source-qualification-01\result.json'),'private-native263-source-acceptance-01.json'),
    @(($data+'\Reviews\private-peer-native263-source-checks-01\checks.json'),'private-native263-source-checks-01.json'),
    @(($data+'\Reviews\private-peer-native263-source-checks-01\result.json'),'private-native263-source-owned-job-01.json'),
    @(($ctl+'\cohort-foundations260-native-owner-01\result.json'),'private-sdk263-native153-progress-01.json'),
    @(($ctl+'\peer-main-queue250-authority-n15-01\result.json'),'queue-pipeline250-followup-05.json')
)
$records=@(foreach($row in $inputs){
    $r=Read-Receipt $row[0];if($r.raw.Length -gt 1MB){throw 'receipt_file_budget'}
    [IO.File]::WriteAllBytes((Join-Path $output $row[1]),$r.raw)
    [ordered]@{name=$row[1];source_record=$r.record}
})
$processes=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'"|Where-Object {$_.CommandLine -like '*resume-private-peer261-after-memory.py*' -or $_.CommandLine -like '*observe-private-peer261-build02.py*'}|Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine)
$state=[ordered]@{kind='axone_private_peer261_263_readback';complete=$true;observed_utc=[DateTime]::UtcNow.ToString('o');
    models_executed_by_snapshot=$false;source262_checks_passed=18;source263_checks_passed=18;physical_test_ids_declared=175;
    completed_preparation_does_not_attest_a_build=$true;full175_native_not_attested_by_snapshot=$true;records=$records;resource_owner_processes=$processes}
[IO.File]::WriteAllText((Join-Path $output 'private-sdk263-readback-01.json'),($state|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $output -File|ForEach-Object {[ordered]@{name=$_.Name;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}})
$manifest=Join-Path $output 'transport-files.json';[IO.File]::WriteAllText($manifest,($rows|ConvertTo-Json -Depth 4)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant();resource_processes=$processes.Count}|ConvertTo-Json -Compress
